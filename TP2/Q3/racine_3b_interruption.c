/* =====================================================================
 * TP Nios II - Partie 3b : coprocesseur racine carree via PIO
 * Le front montant de "done" declenche une INTERRUPTION ; la routine
 * d'interruption ecrit le resultat dans le tableau puis lance le
 * calcul suivant. Meme methodologie de mesure qu'aux parties
 * precedentes (200 cases x 100 essais = 20000 racines).
 *
 * Prerequis Qsys : PIO "done" avec Synchronously capture (RISING),
 * Generate IRQ (EDGE), IRQ reliee au Nios. Puis Generate BSP.
 * ===================================================================== */
#include "system.h"
#include "io.h"                 /* IORD / IOWR : acces direct aux registres, sans cache */
#include "sys/alt_stdio.h"      /* alt_putstr / alt_putchar : bien plus petits que printf */
#include "sys/alt_timestamp.h"
#include "sys/alt_irq.h"
#include "alt_types.h"

/* A ADAPTER : nom du timer "timestamp" tel qu'il apparait dans system.h
 * (ex. TIMER_0_BASE, TIMER_1_BASE, TIMESTAMP_BASE...). */
#define TIMER_TS_BASE 0x81109020

/* A ADAPTER si besoin : noms des PIO tels qu'ils apparaissent dans system.h */
#define RAC_A_BASE      PIO_A_BASE
#define RAC_START_BASE  PIO_START_BASE
#define RAC_S_BASE      PIO_S_BASE
#define RAC_DONE_BASE   PIO_DONE_BASE
#define RAC_DONE_IRQ    PIO_DONE_IRQ
#define RAC_DONE_IC_ID  PIO_DONE_IRQ_INTERRUPT_CONTROLLER_ID

/* Registres du PIO (numero de registre) */
#define PIO_DATA     0
#define PIO_IRQMASK  2
#define PIO_EDGECAP  3

/* Registres du timer 32 bits (numero de registre, cf. tableau du cours) */
#define REG_SNAPL  4
#define REG_SNAPH  5

#define NB_CASES   200u
#define NB_ESSAIS  100u
#define NB_CALCULS (NB_CASES * NB_ESSAIS)   /* 20000 racines */

static volatile alt_u32 tableau[NB_CASES];
static volatile alt_u32 resultats[NB_CASES];

/* Indice de la case en cours de calcul (partage main <-> interruption) */
static volatile alt_u32 idx;

/* Lecture rapide du timer.
 * 1) Ecrire n'importe quelle valeur dans snapl : le timer recopie alors
 *    la valeur courante du compteur dans snapl/snaph (sinon on relit
 *    l'ancienne photo, qui ne bouge pas).
 * 2) Lire snapl (bits 15..0) et snaph (bits 31..16).
 * Le compteur DECOMPTE depuis 0xFFFFFFFF (periode mise par
 * alt_timestamp_start), donc temps ecoule = ~snap = 0xFFFFFFFF - snap. */
static inline __attribute__((always_inline)) alt_u32 mon_timestamp(void)
{
    alt_u32 l, h;
    IOWR(TIMER_TS_BASE, REG_SNAPL, 0);          /* declenche la capture */
    l = IORD(TIMER_TS_BASE, REG_SNAPL) & 0xFFFFu;
    h = IORD(TIMER_TS_BASE, REG_SNAPH);
    return ~((h << 16) | l);
}

/* Lance un calcul : A d'abord, puis start = 1 (maintenu jusqu'a done) */
static inline __attribute__((always_inline)) void lancer(alt_u32 a)
{
    IOWR(RAC_A_BASE, PIO_DATA, a);
    IOWR(RAC_START_BASE, PIO_DATA, 1);
}

/* Routine d'interruption : appelee sur le front montant de done */
#ifdef ALT_ENHANCED_INTERRUPT_API_PRESENT
static void isr_done(void *context)
#else
static void isr_done(void *context, alt_u32 id)
#endif
{
    alt_u32 i = idx;

    resultats[i] = IORD(RAC_S_BASE, PIO_DATA) & 0xFFFFu;  /* lire S          */
    IOWR(RAC_START_BASE, PIO_DATA, 0);                    /* start = 0       */

    /* Acquitter AVANT de relancer : le calcul ne dure qu'environ 18 cycles,
     * son front pourrait sinon etre efface par l'acquittement. */
    IOWR(RAC_DONE_BASE, PIO_EDGECAP, 1);
    (void)IORD(RAC_DONE_BASE, PIO_EDGECAP);   /* relecture : garantit que
                                                 l'acquittement est fait */
    i++;
    idx = i;
    if (i < NB_CASES)
        lancer(tableau[i]);                               /* calcul suivant  */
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

/* Affiche une valeur exprimee en centiemes : 1234 -> "12.34" */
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

    /* Etat de repos du coprocesseur et configuration de l'interruption */
    IOWR(RAC_START_BASE, PIO_DATA, 0);
    IOWR(RAC_DONE_BASE, PIO_EDGECAP, 1);       /* efface un front eventuel */
    IOWR(RAC_DONE_BASE, PIO_IRQMASK, 1);       /* autorise l'IRQ du bit 0  */

#ifdef ALT_ENHANCED_INTERRUPT_API_PRESENT
    alt_ic_isr_register(RAC_DONE_IC_ID, RAC_DONE_IRQ, isr_done, NULL, NULL);
#else
    alt_irq_register(RAC_DONE_IRQ, NULL, isr_done);
#endif

    /* alt_timestamp_start : arrete le timer, met la periode a 0xFFFFFFFF
     * et le relance en mode continu. */
    if (alt_timestamp_start() != 0) {
        alt_putstr("Erreur : pas de timer timestamp dans le BSP.\n");
        while (1);
    }
    freq = alt_timestamp_freq();

    /* ===== Zone chronometree : 100 essais x 200 cases ===== */
    t0 = mon_timestamp();
    __asm__ __volatile__("" ::: "memory");

    for (essai = 0; essai < NB_ESSAIS; ++essai) {
        for (j = 0; j < NB_CASES; ++j)          /* remise a zero */
            resultats[j] = 0;

        idx = 0;
        lancer(tableau[0]);                     /* premier calcul ; la suite */
        while (idx < NB_CASES)                  /* est enchainee par l'IRQ   */
            ;                                   /* (CPU libre ici)           */
    }

    __asm__ __volatile__("" ::: "memory");
    t1 = mon_timestamp();
    /* ===== Fin de la zone chronometree ===== */

    if (t1 < t0) {
        alt_putstr("Erreur : le compteur a fait un tour, mesure invalide.\n");
        while (1);
    }
    ticks = t1 - t0;

    /* Verification (hors mesure) : somme des resultats^2 == somme des A */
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
