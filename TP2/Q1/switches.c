#include <stdio.h>

volatile unsigned short * const sw =
    (volatile unsigned short *)0x82109070;
volatile unsigned short * const ledr =
    (volatile unsigned short *)0x82109060;

int main(void)
{
    while (1) {
        *ledr = *sw;
    }
}