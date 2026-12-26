#include "pi.h"
#ifndef __AVR__
#include <math.h>
#endif

double pi_float_step(pi_float *c, double e)
{
    double u = c->kp * e + c->sum, v = u < c->lo ? c->lo : u > c->hi ? c->hi : u;
    /* the sum waits while the output is at its limit and the error pushes further */
    if (!c->antiwindup || u == v || (u > v) != (e > 0)) c->sum += c->ki * e;
    return v;
}

int32_t pi_fixed_step(pi_fixed *c, int32_t e)
{
    int64_t u = ((int64_t)c->kp * e + c->sum) >> c->shift;
    int32_t v = u < c->lo ? c->lo : u > c->hi ? c->hi : (int32_t)u;
    if (!c->antiwindup || u == v || (u > v) != (e > 0)) c->sum += (int64_t)c->ki * e;
    return v;
}

#ifndef __AVR__ /* the conversion runs on the PC */
/* Values are integers with 15 bits after the point, scaled by in_scale and out_scale. The gains take as many bits as fit into 31. */
void pi_fixed_from(pi_fixed *f, double kp, double ki, double in_scale, double out_scale, double lo, double hi)
{
    double g = kp * in_scale / out_scale, h = ki * in_scale / out_scale;
    f->shift = 0;
    while (f->shift < 30 && fmax(fabs(g), fabs(h)) * (double)(1LL << (f->shift + 1)) < 2147483647.0) f->shift++;
    f->kp = (int32_t)llround(g * (double)(1LL << f->shift));
    f->ki = (int32_t)llround(h * (double)(1LL << f->shift));
    f->lo = (int32_t)llround(lo / out_scale * 32768.0);
    f->hi = (int32_t)llround(hi / out_scale * 32768.0);
    f->sum = 0;
}
#endif
