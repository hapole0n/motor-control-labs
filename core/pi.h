/* PI controller in two versions with the same behaviour: double precision for the simulation on a PC, 32 bit integers for a
   microcontroller without a floating point unit. */
#ifndef PI_H
#define PI_H
#include <stdint.h>

/* ki is already multiplied by the time of one step */
typedef struct { double kp, ki, lo, hi, sum; int32_t antiwindup; } pi_float;
double pi_float_step(pi_float *c, double error);

/* error and output are integers with 15 bits after the point. Gains are scaled by 2^shift. */
typedef struct { int32_t kp, ki, lo, hi; int64_t sum; uint8_t shift, antiwindup; } pi_fixed;
int32_t pi_fixed_step(pi_fixed *c, int32_t error);
void pi_fixed_from(pi_fixed *f, double kp, double ki, double in_scale, double out_scale, double lo, double hi);
#endif
