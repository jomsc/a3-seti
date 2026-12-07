#include "system.h"
#include "io.h"
#include "sys/alt_stdio.h"
#include "sys/alt_timestamp.h"
#include "sys/alt_irq.h"
#include "alt_types.h"

#define TIMER_TS_BASE 0x81109020

#define RAC_A_BASE      PIO_A_BASE
#define RAC_START_BASE  PIO_START_BASE
#define RAC_S_BASE      PIO_S_BASE
#define RAC_DONE_BASE   PIO_DONE_BASE
#define RAC_DONE_IRQ    PIO_DONE_IRQ
#define RAC_DONE_IC_ID  PIO_DONE_IRQ_INTERRUPT_CONTROLLER_ID

#define PIO_DATA     0
#define PIO_IRQMASK  2
#define PIO_EDGECAP  3

#define REG_SNAPL  4
#define REG_SNAPH  5

#define NB_CASES   200u
#define NB_ESSAIS  100u
#define NB_CALCULS (NB_CASES * NB_ESSAIS) // 200*100 = 20000

static volatile alt_u32 tableau[NB_CASES];
static volatile alt_u32 resultats[NB_CASES];

static volatile alt_u32 idx;

static inline __attribute__((always_inline)) alt_u32 mon_timestamp(void)
{
    alt_u32 l, h;
    IOWR(TIMER_TS_BASE, REG_SNAPL, 0);
    l = IORD(TIMER_TS_BASE, REG_SNAPL) & 0xFFFFu;
    h = IORD(TIMER_TS_BASE, REG_SNAPH);
    return ~((h << 16) | l);
}

// lance le calcul
static inline __attribute__((always_inline)) void lancer(alt_u32 a)
{
    IOWR(RAC_A_BASE, PIO_DATA, a);
    IOWR(RAC_START_BASE, PIO_DATA, 1);
}

// est appelle quand done passe a 1
#ifdef ALT_ENHANCED_INTERRUPT_API_PRESENT
static void isr_done(void *context)
#else
static void isr_done(void *context, alt_u32 id)
#endif
{
    alt_u32 i = idx;

    resultats[i] = IORD(RAC_S_BASE, PIO_DATA) & 0xFFFFu;  // lecture S
    IOWR(RAC_START_BASE, PIO_DATA, 0);                    // start = 0

    IOWR(RAC_DONE_BASE, PIO_EDGECAP, 1);
    (void)IORD(RAC_DONE_BASE, PIO_EDGECAP);
    i++;
    idx = i;
    if (i < NB_CASES)
        lancer(tableau[i]);  // lancer le calcul suivant
}

static void afficher_u32(alt_u32 v)
{
    char buf[10];
    int n = 0;
    do {
        buf[n++] = (char)('0' + v % 10u);
        v /= 10u;
    } while (v != 0);
    while (n != 0)
        alt_putchar(buf[--n]);
}

static void ligne(const char *texte, alt_u32 v)
{
    alt_putstr(texte);
    afficher_u32(v);
    alt_putchar('\n');
}


static void afficher_centiemes(alt_u32 v)
{
    afficher_u32(v / 100u);
    alt_putchar('.');
    if (v % 100u < 10u)
        alt_putchar('0');
    afficher_u32(v % 100u);
}

int main(void)
{
    alt_u32 t0, t1, freq, ticks;
    alt_u32 somme_a = 0, somme_carres = 0;
    alt_u32 ticks_moy_x100, ns_moy_x100;
    unsigned int essai, j;

    for (j = 0; j < NB_CASES; ++j)
        tableau[j] = j * j;

    IOWR(RAC_START_BASE, PIO_DATA, 0);
    IOWR(RAC_DONE_BASE, PIO_EDGECAP, 1);
    IOWR(RAC_DONE_BASE, PIO_IRQMASK, 1);

#ifdef ALT_ENHANCED_INTERRUPT_API_PRESENT
    alt_ic_isr_register(RAC_DONE_IC_ID, RAC_DONE_IRQ, isr_done, NULL, NULL);
#else
    alt_irq_register(RAC_DONE_IRQ, NULL, isr_done);
#endif

    if (alt_timestamp_start() != 0) {
        alt_putstr("Erreur : pas de timer timestamp dans le BSP.\n");
        while (1);
    }
    freq = alt_timestamp_freq();

    t0 = mon_timestamp();
    __asm__ __volatile__("" ::: "memory");

    for (essai = 0; essai < NB_ESSAIS; ++essai) {
        for (j = 0; j < NB_CASES; ++j)          // remise à zero
            resultats[j] = 0;

        idx = 0;
        lancer(tableau[0]);                     // calcul racines
        while (idx < NB_CASES)
            ;                                 
    }

    __asm__ __volatile__("" ::: "memory"); // empeche le compilateur de bouger quoi que ce soit au dessus (optimisation) pour ne pas fausser la mesure
    t1 = mon_timestamp();
    // fin chronométrage

    if (t1 < t0) {
        alt_putstr("Erreur : le compteur a fait un tour, mesure invalide.\n");
        while (1);
    }
    ticks = t1 - t0;

    // vérification valeur racines
    for (j = 0; j < NB_CASES; ++j) {
        somme_a      += tableau[j];
        somme_carres += resultats[j] * resultats[j];
    }

    ticks_moy_x100 = (ticks / NB_CALCULS) * 100u
                   + ((ticks % NB_CALCULS) * 100u) / NB_CALCULS;
    ns_moy_x100 = ticks_moy_x100 * (1000000000u / freq);

    alt_putstr("\nRACINE CARREE - COPROCESSEUR PIO - INTERRUPTION (3b)\n");
    ligne("Nombre de racines       : ", NB_CALCULS);
    ligne("Frequence timer (Hz)    : ", freq);
    ligne("Ticks total (20000)     : ", ticks);
    ligne("Temps total (us)        : ", ticks / (freq / 1000000u));
    alt_putstr("Ticks moyens / racine   : ");
    afficher_centiemes(ticks_moy_x100);
    alt_putstr("\nTemps moyen / racine(ns): ");
    afficher_centiemes(ns_moy_x100);
    alt_putchar('\n');
    ligne("Somme des A             : ", somme_a);
    ligne("Somme des resultats^2   : ", somme_carres);
    alt_putstr(somme_a == somme_carres ? "Verification            : OK\n"
                                       : "Verification            : ERREUR\n");

    while (1);
    return 0;
}
