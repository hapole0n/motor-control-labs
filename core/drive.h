/* DC motor with a separate field winding, H bridge with real switching, cascade of three controllers.
   The same controllers exist twice: in double precision and in 32 bit integers, as for a microcontroller. */
#ifndef DRIVE_H
#define DRIVE_H
#include "pi.h"

typedef struct {
    /* motor */
    double ra, la, rf, lf, laf, j, b, tf;
    /* bridge */
    double vdc, vf, ron, vdiode, fpwm, deadtime;
    int32_t transistors;   /* 2: one switches, one stays on, diodes carry the rest. 3: the switching leg is complementary */
    int32_t mode;          /* 0 duty, 1 speed controller straight to the duty, 2 current, 3 speed and current, 4 position, speed and current */
    int32_t fixed;         /* 1: controllers in integers */
    int32_t antiwindup;
    /* controllers */
    double kp_i, ki_i, kp_w, ki_w, kp_p, i_max, w_max;
    double brake;          /* deceleration that the position loop counts on, rad/s^2, 0: no limit */
    double ref_filter;     /* time constant of the filter on the speed reference, s */
    int32_t divide;        /* the speed loop runs once in so many periods of the current loop */
    double w_filter;       /* time constant of the speed measurement, s */
    int32_t adc_bits, encoder_lines; /* 0 means an ideal sensor */
    int32_t field_on;      /* 1: the field current is already there at the start */
    double w0;
    double sum0;           /* starting value of the sum in the speed controller */
} drive_config;

enum { OUT_T, OUT_W, OUT_TH, OUT_I, OUT_IF, OUT_DUTY, OUT_IREF, OUT_WREF, OUT_TE, OUT_COLS };

/* ref: reference for every period of the bridge, load: torque on the shaft, out: one row for every period, wave: optional samples of
   voltage and current inside the periods. Returns the number of steps of the model. */
int64_t drive_run(const drive_config *c, const double *ref, const double *load, int32_t periods, int32_t substeps, double *out, double *wave, int32_t wave_from, int32_t wave_periods);

#endif
