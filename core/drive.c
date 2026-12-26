#include "drive.h"
#include <math.h>

#define I_SCALE 128.0   /* A, W_SCALE rad/s: full range of the integers */
#define W_SCALE 512.0

static double quant(double x, double range, int bits)
{
    if (bits <= 0) return x;
    double lsb = 2.0 * range / (double)(1 << bits), v = floor(x / lsb + 0.5) * lsb;
    return v > range ? range : v < -range ? -range : v;
}

/* Voltage of the bridge. d is the duty with its sign, on says that the upper transistor conducts, dead that both are off. */
static double bridge(const drive_config *c, double d, int on, int dead, double i, int *open)
{
    double s = d < 0 ? -1.0 : 1.0, ii = i * s; /* everything seen in the direction of the duty */
    *open = 0;
    if (on && !dead) return s * (c->vdc - 2 * c->ron * ii);
    if (!dead && c->transistors == 3) return s * (-2 * c->ron * ii);
    if (ii > 1e-9) return s * (-c->vdiode - c->ron * ii);              /* the current goes round through the lower diode */
    if (ii < -1e-9) return s * (c->vdc + c->vdiode - c->ron * ii);     /* against the supply, through the upper diode */
    *open = 1;
    return 0;
}

/* Speed that may be asked for at a given distance from the target. Close to it the speed is proportional to the distance, further away
   it is the speed from which the drive can still stop in time. Both parts meet with the same value and slope. */
static double approach(const drive_config *c, double e)
{
    double a = fabs(e), v = c->kp_p * a;
    if (c->brake > 0) {
        double edge = c->brake / (c->kp_p * c->kp_p);
        if (a > edge) v = sqrt(2 * c->brake * (a - edge / 2));
    }
    if (v > c->w_max) v = c->w_max;
    return e < 0 ? -v : v;
}

int64_t drive_run(const drive_config *c, const double *ref, const double *load, int32_t periods, int32_t sub, double *out, double *wave, int32_t wf, int32_t wp)
{
    const double tp = 1.0 / c->fpwm, h = tp / sub, two_pi = 6.283185307179586;
    double i = 0, f = c->field_on ? c->vf / c->rf : 0, w = c->w0, th = 0, duty = 0, next = 0, iref = 0, wref = 0, wset = w, wm = w, th_old = 0;
    pi_float pi = {c->kp_i, c->ki_i, -1, 1, 0, c->antiwindup}, pw = {c->kp_w, c->ki_w, -c->i_max, c->i_max, 0, c->antiwindup};
    if (c->mode == 1) { pw.lo = 0; pw.hi = 1; } /* one direction of rotation, as in the laboratory */
    pi_fixed qi, qw;
    pi_fixed_from(&qi, c->kp_i, c->ki_i, I_SCALE, 1.0, -1, 1);
    pi_fixed_from(&qw, c->kp_w, c->ki_w, W_SCALE, c->mode == 1 ? 1.0 : I_SCALE, pw.lo, pw.hi);
    qi.antiwindup = qw.antiwindup = c->antiwindup;
    pw.sum = c->sum0;
    int64_t steps = 0;
    int dead_steps = (int)(c->deadtime / h + 0.5);
    for (int32_t k = 0; k < periods; k++) {
        /* sampling in the middle of the pause of the transistor, there the current has its mean value */
        double im = quant(i, I_SCALE, c->adc_bits);
        if (k % c->divide == 0) {
            double ts = tp * c->divide, pos = th, raw = w;
            if (c->encoder_lines > 0) { double q = two_pi / (4.0 * c->encoder_lines); pos = floor(th / q) * q; raw = k ? (pos - th_old) / ts : w; th_old = pos; }
            wm += (raw - wm) * (c->w_filter > 0 ? ts / (c->w_filter + ts) : 1.0);
            if (c->mode == 4) wref = approach(c, ref[k] - pos);
            else wref = ref[k];
            wset += (wref - wset) * (c->ref_filter > 0 && c->mode != 4 ? ts / (c->ref_filter + ts) : 1.0);
            if (c->mode == 1 || c->mode >= 3) {
                double e = wset - wm, u;
                if (c->fixed) u = pi_fixed_step(&qw, (int32_t)lrint(e / W_SCALE * 32768.0)) / 32768.0 * (c->mode == 1 ? 1.0 : I_SCALE);
                else u = pi_float_step(&pw, e);
                if (c->mode == 1) next = u; else iref = u;
            }
        }
        if (c->mode == 0) next = ref[k];
        if (c->mode == 2) iref = ref[k];
        if (c->mode >= 2) {
            double e = iref - im;
            next = c->fixed ? pi_fixed_step(&qi, (int32_t)lrint(e / I_SCALE * 32768.0)) / 32768.0 : pi_float_step(&pi, e);
        }
        double te = c->laf * f * i;
        double *row = out + (int64_t)k * OUT_COLS;
        row[OUT_T] = k * tp; row[OUT_W] = w; row[OUT_TH] = th; row[OUT_I] = i; row[OUT_IF] = f; row[OUT_DUTY] = duty;
        row[OUT_IREF] = iref; row[OUT_WREF] = c->mode == 4 ? wref : ref[k]; row[OUT_TE] = te;

        /* one period: pause, pulse in the middle, pause. The new duty works from the next period on, as in a timer with a shadow register */
        double a = fabs(duty) > 1 ? 1 : fabs(duty);
        int p0 = (int)((1 - a) / 2 * sub + 0.5), p1 = sub - p0;
        for (int s = 0; s < sub; s++) {
            int on = s >= p0 && s < p1, dead = c->transistors == 3 && dead_steps && p1 > p0 && ((s >= p0 && s < p0 + dead_steps) || (s >= p1 && s < p1 + dead_steps)), open;
            double v = bridge(c, duty, on, dead, i, &open), e = c->laf * f * w;
            if (open) { v = e; if (fabs(e) > c->vdc) v = e > 0 ? c->vdc + c->vdiode : -c->vdc - c->vdiode; }
            double di = (v - c->ra * i - e) / c->la, i2 = i + h * di;
            int diodes = c->transistors == 2 ? !on : dead;
            if (diodes && i * i2 < 0) i2 = 0; /* a diode does not let the current turn round */
            double tq = c->laf * f * 0.5 * (i + i2) - load[k] - c->b * w, fr = c->tf;
            double acc;
            if (w == 0 && fabs(tq) <= fr) acc = 0; else acc = (tq - (w > 0 || (w == 0 && tq > 0) ? fr : -fr)) / c->j;
            double w2 = w + h * acc;
            if (w * w2 < 0) w2 = 0; /* friction stops, it does not push back */
            if (wave && k >= wf && k < wf + wp) { double *q = wave + ((int64_t)(k - wf) * sub + s) * 3; q[0] = (k + (double)s / sub) * tp; q[1] = v; q[2] = i; }
            th += h * 0.5 * (w + w2);
            f += h * (c->vf - c->rf * f) / c->lf;
            i = i2;
            w = w2;
        }
        steps += sub;
        duty = next;
    }
    return steps;
}
