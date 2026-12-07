#include "system.h"
#include "io.h"   
#include "sys/alt_stdio.h"
#include "sys/alt_timestamp.h"
#include "alt_types.h"

#define TIMER_TS_BASE 0x81109020

#define RAC_A_BASE      PIO_A_BASE
#define RAC_START_BASE  PIO_START_BASE
#define RAC_S_BASE      PIO_S_BASE
#define RAC_DONE_BASE   PIO_DONE_BASE

#define PIO_DATA   0

#define REG_SNAPL  4
#define REG_SNAPH  5

#define NB_CASES   200u
#define NB_ESSAIS  100u
#define NB_CALCULS (NB_CASES * NB_ESSAIS)   // 200*100 = 20000

static volatile alt_u32 tableau[NB_CASES];
static volatile alt_u32 resultats[NB_CASES];

static inline __attribute__((always_inline)) alt_u32 mon_timestamp(void)
{
    alt_u32 l, h;
    IOWR(TIMER_TS_BASE, REG_SNAPL, 0);          /* declenche la capture */
    l = IORD(TIMER_TS_BASE, REG_SNAPL) & 0xFFFFu;
    h = IORD(TIMER_TS_BASE, REG_SNAPH);
    return ~((h << 16) | l);
}

// Racine carree par le coprocesseur avec n = 16
static inline __attribute__((always_inline)) alt_u32 racine_hw(alt_u32 a)
{
    alt_u32 s;
    IOWR(RAC_A_BASE, PIO_DATA, a);              // 1) donnee d'abord      
    IOWR(RAC_START_BASE, PIO_DATA, 1);          // 2) start = 1           
    while ((IORD(RAC_DONE_BASE, PIO_DATA) & 1u) == 0)
        ;                                       // 3) scrutation de done  
    s = IORD(RAC_S_BASE, PIO_DATA) & 0xFFFFu;   // 4) lecture du resultat 
    IOWR(RAC_START_BASE, PIO_DATA, 0);          // 5) start = 0           
    return s;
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

    // test rapide (pas mesuré)
    alt_putstr("\nTest coprocesseur : sqrt(0,1,2,15,16,0xFFFFFFFF) = ");
    afficher_u32(racine_hw(0));          alt_putchar(' ');
    afficher_u32(racine_hw(1));          alt_putchar(' ');
    afficher_u32(racine_hw(2));          alt_putchar(' ');
    afficher_u32(racine_hw(15));         alt_putchar(' ');
    afficher_u32(racine_hw(16));         alt_putchar(' ');
    afficher_u32(racine_hw(0xFFFFFFFFu));
    alt_putstr("   (attendu : 0 1 1 3 4 65535)\n");

    
    if (alt_timestamp_start() != 0) {
        alt_putstr("Erreur : pas de timer timestamp dans le BSP.\n");
        while (1);
    }
    freq = alt_timestamp_freq();

    t0 = mon_timestamp();
    __asm__ __volatile__("" ::: "memory");

    for (essai = 0; essai < NB_ESSAIS; ++essai) {
        for (j = 0; j < NB_CASES; ++j) // remise a zero
            resultats[j] = 0;
        for (j = 0; j < NB_CASES; ++j) // calcul racines
            resultats[j] = racine_hw(tableau[j]);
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

    alt_putstr("\nRACINE CARREE - COPROCESSEUR PIO - SCRUTATION (3a)\n");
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
