/* Counts the clock cycles of the integer controllers on an ATmega328P. Timer 1 runs with the clock of the processor.
   Prints one line on the serial port: cycles of the current controller, cycles of the speed controller, cycles of an empty measurement. */
#include <avr/interrupt.h>
#include <avr/io.h>
#include <avr/sleep.h>
#include "../core/pi.h"

static void put(char c) { while (!(UCSR0A & (1 << UDRE0))) {} UDR0 = c; }
static void number(uint16_t n) { char b[6]; uint8_t i = 0; do { b[i++] = '0' + n % 10; n /= 10; } while (n); while (i) put(b[--i]); }

/* Gains of the drive in this repository, written by tools/avr_cycles.py */
#include "gains.h"

int main(void)
{
    static pi_fixed current = CURRENT, speed = SPEED;
    static volatile int32_t error[8] = {4096, -4096, 120, -7, 0, 32767, -32768, 900}, sink;
    (void)sink;
    uint16_t most_i = 0, most_w = 0, empty;
    UCSR0B = 1 << TXEN0;
    UBRR0 = 0;
    TCCR1A = 0;
    TCCR1B = 1;
    uint16_t t = TCNT1; empty = TCNT1 - t;
    for (uint8_t k = 0; k < 64; k++) {
        int32_t e = error[k & 7];
        t = TCNT1; sink = pi_fixed_step(&current, e); uint16_t a = TCNT1 - t;
        t = TCNT1; sink = pi_fixed_step(&speed, e); uint16_t b = TCNT1 - t;
        if (a > most_i) most_i = a;
        if (b > most_w) most_w = b;
    }
    number(most_i); put(' '); number(most_w); put(' '); number(empty); put('\n');
    while (!(UCSR0A & (1 << TXC0))) {}
    cli();
    sleep_enable();
    sleep_cpu();
}
