from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak,
    KeepTogether, Preformatted,
)

ROOT = Path('/Users/comecervantes/a3-seti')
OUT = ROOT / 'output/pdf/fiche_revision_nios_vhdl.pdf'
OUT.parent.mkdir(parents=True, exist_ok=True)
FONTS = Path('/System/Library/Fonts/Supplemental')
pdfmetrics.registerFont(TTFont('Arial', str(FONTS / 'Arial.ttf')))
pdfmetrics.registerFont(TTFont('Arial-Bold', str(FONTS / 'Arial Bold.ttf')))
pdfmetrics.registerFont(TTFont('Mono', str(FONTS / 'Courier New.ttf')))
pdfmetrics.registerFontFamily('Arial', normal='Arial', bold='Arial-Bold', italic='Arial', boldItalic='Arial-Bold')

INK = colors.HexColor('#16304A')
TEAL = colors.HexColor('#007E87')
PALE = colors.HexColor('#EAF4F5')
GRAY = colors.HexColor('#526374')
STYLES = {
    'title': ParagraphStyle('title', fontName='Arial-Bold', fontSize=22, leading=25, textColor=INK, spaceAfter=4),
    'subtitle': ParagraphStyle('subtitle', fontName='Arial', fontSize=10, leading=12, textColor=GRAY, spaceAfter=9),
    'h': ParagraphStyle('h', fontName='Arial-Bold', fontSize=11.5, leading=14, textColor=TEAL, spaceBefore=8, spaceAfter=4),
    'p': ParagraphStyle('p', fontName='Arial', fontSize=9.9, leading=12.5, textColor=INK, spaceAfter=4),
    'small': ParagraphStyle('small', fontName='Arial', fontSize=8, leading=10, textColor=GRAY, spaceAfter=3),
    'cell': ParagraphStyle('cell', fontName='Arial', fontSize=9.1, leading=11.4, textColor=INK),
    'head': ParagraphStyle('head', fontName='Arial-Bold', fontSize=9.1, leading=11.4, textColor=colors.white),
    'code': ParagraphStyle('code', fontName='Mono', fontSize=8.4, leading=10.5, textColor=INK, leftIndent=7, spaceAfter=5, spaceBefore=3),
}
story = []

def p(text, style='p'):
    story.append(Paragraph(text, STYLES[style]))

def h(text):
    p(text, 'h')

def title(kicker, text, sub):
    p(kicker, 'small')
    p(text, 'title')
    p(sub, 'subtitle')

def table(headers, rows, widths):
    data = [[Paragraph(x, STYLES['head']) for x in headers]]
    data += [[Paragraph(str(x), STYLES['cell']) for x in row] for row in rows]
    t = Table(data, colWidths=widths, repeatRows=1, hAlign='LEFT')
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), INK),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#F2F6F8'), colors.white]),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 7),
        ('RIGHTPADDING', (0, 0), (-1, -1), 7),
        ('TOPPADDING', (0, 0), (-1, -1), 4.5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4.5),
        ('LINEBELOW', (0, 0), (-1, 0), .5, INK),
    ]))
    story.append(t)
    story.append(Spacer(1, 5))

def box(text):
    t = Table([[Paragraph(text, STYLES['p'])]], colWidths=[511])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), PALE),
        ('BOX', (0, 0), (-1, -1), .5, colors.HexColor('#B5D8DA')),
        ('LEFTPADDING', (0, 0), (-1, -1), 9),
        ('RIGHTPADDING', (0, 0), (-1, -1), 9),
        ('TOPPADDING', (0, 0), (-1, -1), 7),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(t)

def code(text):
    story.append(Preformatted(text, STYLES['code']))

title('FICHE DE RÉVISION / MASTER SETI', 'Nios II : le système',
      '1 / 4 - Comprendre les blocs, les outils et les choix de mémoire')
p('<b>Nios II est un processeur RISC 32 bits configurable, implanté dans la logique du FPGA</b> (softcore). '
  'Le programme C est exécuté par ce processeur. Le VHDL décrit le matériel : processeur et périphériques sont reliés dans un système embarqué.')
h('1. Les éléments du système du TP')
table(['Élément', 'Rôle à retenir'], [
    ['CPU Nios II', 'Exécuter les instructions du programme.'],
    ['Mémoire', 'Stocker les instructions et les données.'],
    ['Interconnexion Avalon', 'Acheminer les accès du processeur vers les mémoires et les périphériques.'],
    ['PIO', 'Lire ou écrire des signaux : switches, LED, start, done, opérande, résultat.'],
    ['Timer', 'Mesurer un intervalle en ticks ; éventuellement générer des interruptions.'],
    ['JTAG UART / SysID', 'Communication avec la console / identification du système matériel.'],
], [131, 380])
h('2. La chaîne de conception : savoir qui fait quoi')
p('<b>Qsys / SOPC Builder</b> : choisir CPU, mémoires, caches et périphériques ; connecter horloge/reset et interfaces ; '
  'attribuer les adresses sans recouvrement ; générer le système.')
p('<b>Quartus</b> : intégrer le système au VHDL de niveau supérieur, importer les affectations de broches, compiler le matériel et programmer le FPGA. '
  'Dans le TP : CLOCK_50 pour l’horloge, KEY[0] pour le reset, dont il faut respecter la polarité.')
p('<b>Nios IDE et BSP (Board Support Package)</b> : associer le projet C au fichier <b>.sopcinfo</b> correspondant. Ce fichier décrit la configuration matérielle '
  'et sa carte d’adresses. Le BSP fournit les éléments logiciels adaptés au matériel ; <b>system.h</b> contient notamment les adresses de base et les fréquences.')
p('<b>BSP Editor / Linker Script</b> : choisir le timer timestamp et placer <b>.text</b> (instructions) et <b>.rwdata</b> (données initialisées modifiables). '
  'Le sujet demande les vecteurs reset et exception dans la SSRAM. Après modification du BSP : le régénérer. '
  'Après modification du matériel : régénérer le système, recompiler/programmer le FPGA et mettre à jour le BSP correspondant.')
h('3. Versions du CPU et mémoires étudiées')
table(['Version', 'Compromis et caches dans le TP'], [
    ['Nios II/e : economy', 'Peu de ressources, performances modestes ; sans cache.'],
    ['Nios II/s : standard', 'Compromis ; cache d’instructions.'],
    ['Nios II/f : fast', 'Performances élevées, plus de ressources ; caches d’instructions et de données.'],
], [153, 358])
p('<b>Onchip</b> : mémoire interne au FPGA, capacité limitée et accès rapides. '
  '<b>SSRAM</b> : mémoire statique synchrone externe. <b>SDRAM</b> : mémoire dynamique externe, contrôleur et rafraîchissement ; PLL demandée dans le TP.')
box('<b>À retenir :</b> un cache conserve des copies proches du CPU. Un <b>hit</b> évite l’accès à la mémoire plus lente ; '
    'un <b>miss</b> nécessite d’aller chercher la donnée ou l’instruction. Le gain dépend du programme, des accès et de la taille du cache.')
p('Sources : sujet TP Nios, p. 1-3 ; rapport, p. 12-14. Le sujet étudie les caches de 512 o et 2 ko ; votre tableau de mesures retient 2 ko.', 'small')

story.append(PageBreak())
title('NIOS II / ACCÈS MATÉRIEL ET CHRONOMÉTRAGE', 'Lire, écrire, mesurer',
      '2 / 4 - PIO, caches et calcul des performances')
h('4. Périphériques mappés en mémoire et piège du cache')
p('Chaque périphérique expose des registres à des <b>adresses</b>. Le CPU lit un registre d’entrée ou écrit un registre de sortie. '
  'Dans la première manipulation : un PIO d’entrée de 10 bits pour SW, un PIO de sortie de 10 bits pour LEDR, et un PIO d’entrée de 1 bit pour signaler une nouvelle donnée.')
code('#include "system.h"\n#include "altera_avalon_pio_regs.h"\n\nvaleur = IORD_ALTERA_AVALON_PIO_DATA(SW_BASE);\nIOWR_ALTERA_AVALON_PIO_DATA(LEDR_BASE, valeur);')
p('Les noms de base dépendent de votre système. La boucle principale surveille le signal « nouvelle donnée », puis lit SW et met LEDR à jour.')
box('<b>Piège classique :</b> <b>volatile</b> empêche le compilateur de supprimer certains accès ; il <b>ne contourne pas le cache de données</b> du Nios II. '
    'Les macros <b>IORD / IOWR</b> et les macros de périphériques appropriées réalisent les accès matériels sans passer par ce cache. '
    'Une lecture ordinaire avec cache pourrait renvoyer une ancienne valeur.')
p('Vérification technique : <link href="https://www.intel.com/programmable/technical-pdfs/683525.pdf" color="#007E87">Intel, Nios II Software Developer Handbook, § 10.4</link>.', 'small')
h('5. Timer : les trois fonctions à connaître')
table(['Fonction / mécanisme', 'Utilité'], [
    ['alt_timestamp_start()', 'Initialiser / démarrer le timer timestamp sélectionné dans le BSP.'],
    ['alt_timestamp()', 'Lire le timestamp fourni par la HAL (Hardware Abstraction Layer).'],
    ['alt_timestamp_freq()', 'Connaître la fréquence du timestamp en ticks par seconde.'],
    ['Snapshot', 'Figer une image cohérente du compteur, puis lire les moitiés basse et haute.'],
], [174, 337])
p('Le compteur brut du timer Avalon est <b>décroissant</b>. Pour une mesure sans rechargement : début - fin. '
  'Un timestamp croissant se traite avec fin - début. La lecture directe doit donc préciser sa convention. '
  'Le snapshot évite de mélanger deux instants lors de la lecture des deux moitiés.')
h('6. Formules indispensables')
box('<b>Temps total = Δticks / f_timer</b><br/>'
    '<b>Temps moyen par racine = Δticks / (f_timer × 20 000)</b><br/>'
    '<b>Temps matériel = nombre de cycles / f_clk</b><br/>'
    '<b>Accélération = temps de référence / temps de la nouvelle version</b>')
p('<b>À 50 MHz : 1 tick = 20 ns.</b> Exemple : 2 000 000 ticks représentent 40 ms ; répartis sur 20 000 racines, cela fait <b>2 µs par racine</b>. '
  'Les ticks ne sont des cycles CPU que si les deux fréquences sont identiques.')
h('7. Ce que le benchmark doit mesurer')
p('Le sujet impose <b>200 valeurs A[i] = i², de i = 0 à 199, répétées 100 fois</b> : 20 000 calculs, résultat attendu S[i] = i. '
  'Les calculs doivent réellement être exécutés ; un compilateur peut sinon supprimer ou simplifier un travail inutile.')
p('Garder les <b>printf hors de la zone chronométrée</b>, utiliser un timer de plage suffisante et comparer à conditions connues : '
  'même largeur, même algorithme, fréquence, optimisation, placement mémoire et état des caches. Répéter les mesures ; tenir compte du coût des lectures du timer et des appels.')
p('Dans votre rapport : lecture HAL ≈ 75,29 ticks, lecture personnalisée = 40 ticks, soit ≈ 1,506 µs contre 0,800 µs à 50 MHz. '
  'La méthode directe est la plus rapide dans ces relevés ; ce classement est à mesurer sur le système étudié.')
p('Sources : sujet TP Nios, p. 2-3 ; rapport, p. 13-14 ; TP2/2a_timer/comparaison_timer.c.', 'small')

story.append(PageBreak())
title('NIOS II / ACCÉLÉRATION MATÉRIELLE', 'Comparer les solutions',
      '3 / 4 - Logiciel, coprocesseur, interruption et instruction personnalisée')
h('8. Les quatre façons de réaliser le calcul')
table(['Solution', 'Fonctionnement et coût'], [
    ['Logiciel C', 'Le CPU exécute toutes les opérations de l’algorithme. Une itération C nécessite plusieurs instructions, parfois plusieurs cycles chacune.'],
    ['Coprocesseur via PIO', 'Écrire l’opérande, commander start, attendre done, lire le résultat. Le temps inclut les accès PIO et le protocole.'],
    ['Instruction personnalisée', 'Appeler une opération matérielle intégrée au chemin d’exécution du CPU, en parallèle de l’ALU. Le TP emploie une instruction multicycle.'],
    ['Composant Qsys direct', 'Exposer le calculateur comme périphérique avec sa propre interface, par exemple des registres Avalon-MM ; éviter l’ensemble de PIO intermédiaires.'],
], [151, 360])
h('9. Scrutation ou interruption ?')
p('<b>Scrutation (polling)</b> : le programme relit done dans une boucle. C’est simple et souvent efficace pour un calcul très court, '
  'mais le CPU passe son attente à surveiller le matériel.')
p('<b>Interruption</b> : le périphérique avertit le CPU, qui exécute une routine de service (ISR). '
  'Prévoir configuration des autorisations et acquittement de la cause. Le programme peut faire un autre travail pendant l’attente, '
  'mais l’entrée/sortie d’interruption et la routine ajoutent du temps.')
box('<b>Une interruption n’accélère pas automatiquement le calcul.</b> Elle peut libérer du temps CPU tout en augmentant le délai total de récupération du résultat. '
    'Dans votre TP, l’interruption est plus lente que la scrutation pour ce calcul court.')
h('10. Instruction multicycle : le protocole à distinguer')
p('Une instruction personnalisée peut être combinatoire ou multicycle. Dans le cas multicycle de durée variable, '
  'le CPU lance le calcul avec <b>start</b> et attend <b>done</b>, avec un <b>result</b> valide. '
  'L’instruction est <b>bloquante pour l’exécution du programme</b> ; ce mécanisme diffère d’un coprocesseur lancé indépendamment.')
p('L’interface usuelle utilise dataa, datab, result, clk, reset, start, done et clk_en. '
  'Le start de l’instruction est une <b>impulsion d’un cycle</b> ; les registres doivent respecter clk_en. '
  'Le protocole doit donc être adapté au module VHDL du TP, dont start est maintenu jusqu’à récupération du résultat.')
p('Précisions : <link href="https://docs.altera.com/r/docs/683242/current/nios-ii-custom-instruction-user-guide/multicycle-custom-instruction-timing" color="#007E87">Altera, chronogramme multicycle</link> ; '
  '<link href="https://docs.altera.com/r/docs/683689/current/embedded-design-handbook/creating-nios-ii-custom-instructions" color="#007E87">Altera, intégration et caractère bloquant</link>.', 'small')
h('11. Vos résultats : retenir les tendances et les expliquer')
table(['Version mesurée', 'Temps / racine', 'Gain / logiciel'], [
    ['Logiciel, Nios f', '79 µs', '1'],
    ['PIO + scrutation', '2,621 µs', '≈ 30,1'],
    ['PIO + interruption', '5,911 µs', '≈ 13,4'],
    ['Instruction personnalisée', '1,597 µs', '≈ 49,5'],
], [247, 133, 131])
p('L’instruction personnalisée est la plus rapide <b>parmi vos versions mesurées</b>. '
  'Le composant Qsys direct n’a pas été mesuré. Ces gains supposent des largeurs et conditions comparables ; '
  'le rapport ne précise pas le nombre d’itérations du benchmark logiciel.')
p('Autre résultat : Onchip donne 504 / 113 / 79 µs pour Nios e / s / f ; SDRAM donne 1 500 / 301 / 79 µs. '
  'Le cache peut atténuer le coût d’une mémoire externe quand le travail tient dedans. Les 79 µs identiques ne prouvent pas que les mémoires ont la même vitesse.')
p('Sources : sujet TP Nios, p. 3-4 ; rapport, p. 14-16. Les valeurs sont propres à vos mesures, pas des performances universelles.', 'small')

story.append(PageBreak())
title('VHDL / COMPLÉMENT CIBLÉ', 'Décrire et lire le matériel',
      '4 / 4 - Syntaxe utile, algorithme de racine et compromis d’architecture')
h('12. Les règles VHDL qui tombent facilement en QCM')
p('<b>entity</b> : interface ; <b>architecture</b> : réalisation ; <b>generic</b> : paramètre fixé à l’élaboration ; '
  '<b>port map</b> : connexions d’une instance. Les blocs et processus s’exécutent concurremment ; les instructions d’un processus suivent leur ordre.')
p('<b>Combinatoire</b> : dépend des entrées, sans mémoire ; affecter toutes les sorties dans tous les cas pour éviter un latch. '
  '<b>Séquentiel</b> : contient de la mémoire, souvent mise à jour sur rising_edge(clk). Un reset testé avant ce test de front est asynchrone.')
p('<b>Signal : &lt;=</b>, mise à jour différée après la suspension du processus. <b>Variable : :=</b>, mise à jour immédiate dans le processus. '
  'Une variable peut représenter un registre si sa valeur est conservée entre les fronts, comme R dans votre TP.')
code('-- Dans un processus horloge, avec les anciennes valeurs :\nR := expression_du_nouveau_reste;\nif R >= 0 then              -- lit le NOUVEAU R\n    Z <= (Z sll 1) + 1;\nelse\n    Z <= Z sll 1;\nend if;')
p('Avec un <b>signal R</b> et R &lt;= expression, le test suivant lirait encore l’ancien R. '
  'Utiliser numeric_std : <b>unsigned</b> pour D et Z, <b>signed</b> pour R ; std_logic_vector ne porte pas à lui seul une interprétation arithmétique. '
  'Agrandir avec <b>resize avant un décalage</b> si les bits de poids fort doivent être conservés.')
h('13. Racine entière : largeur, boucle et protocole')
box('<b>Entrée A sur 2n bits → résultat Z sur n bits ; Z = floor(sqrt(A)).</b><br/>'
    'Une itération traite deux bits d’entrée et construit un bit du résultat : <b>n itérations</b>.<br/>'
    '<b>TP Nios : A sur 32 bits → n = 16.</b> <b>TP VHDL : A sur 64 bits → n = 32.</b>')
p('Initialiser D = A, R = 0, Z = 0. À chaque itération, p est la paire de poids fort de D. '
  'Avec les anciennes valeurs : <b>R′ = 4R + p - (4Z + 1)</b> si R ≥ 0 ; sinon <b>R′ = 4R + p + (4Z + 3)</b>. '
  'Puis <b>Z′ = 2Z + 1 si R′ ≥ 0, sinon 2Z</b>, et D est décalé de deux bits vers la gauche. '
  'Exemples : sqrt_entier(15) = 3 ; sqrt_entier(512) = 22.')
p('L’automate suit <b>attente → initialisation → calcul → fin</b>. Start lance l’opération ; done indique que le résultat est valide. '
  'Dans vos architectures, start reste à 1 jusqu’à récupération, puis revient à 0 pour réarmer.')
h('14. Chemin de données, commande et nombre de cycles')
p('<b>Chemin de données</b> : registres, multiplexeurs, additionneur. <b>Unité de contrôle</b> : automate et commandes. '
  'Dans votre version structurelle : CSM mémorise l’état ; NSC calcule l’état suivant ; OC calcule les sorties. '
  'Le compteur est dans la commande ; « un additionneur » désigne le chemin de données.')
p('Pour garder un seul additionneur : X = (4R) OR p ; Y = NOT(4Z) si R ≥ 0, sinon 4Z + 3 ; R′ = X + Y. '
  'En complément à deux, <b>NOT(x) = -x - 1</b> à largeur fixée. Les décalages constants et concaténations remplacent plusieurs opérations arithmétiques.')
p('<b>Vos deux circuits font n cycles d’itération.</b> Depuis le front acceptant start jusqu’à done : '
  '<b>QA = n + 2</b>, <b>QB = n + 1</b>. Pour n = 32 : 34 et 33 périodes. '
  'Avec les Fmax du rapport : QA, 115 MHz et 312 éléments logiques, ≈ 296 ns ; QB, 152 MHz et 211 éléments logiques, ≈ 217 ns. '
  'La période choisie dans ModelSim ne mesure pas la Fmax du circuit.')
h('15. Ce que l’étude du multiplicateur veut faire comprendre')
p('Une boucle for à bornes fixes peut être <b>déroulée en matériel</b> : elle ne crée pas automatiquement un cycle par tour. '
  'Le séquentiel réutilise des ressources sur plusieurs cycles. Comparer <b>Ncycles / Fmax</b>, les ressources et le débit. '
  'Un pipeline de k étages peut produire un résultat par cycle après remplissage, avec une latence d’environ k cycles. '
  'Un additionneur carry-save réduit les propagations de retenue dans une somme de nombreux produits partiels.')
p('Sources : sujet TP VHDL ; rapport, p. 2-11 ; sqrt_seq.vhd et QB_simplifie ; étude du multiplicateur, p. 3-18.', 'small')

def footer(canvas, doc):
    canvas.saveState()
    w, _ = A4
    canvas.setStrokeColor(colors.HexColor('#CCD8E1'))
    canvas.line(42, 34, w-42, 34)
    canvas.setFont('Arial', 8)
    canvas.setFillColor(GRAY)
    canvas.drawString(42, 21, 'Nios II / VHDL - Synthèse des documents disponibles')
    canvas.drawRightString(w-42, 21, str(doc.page))
    canvas.restoreState()

doc = SimpleDocTemplate(str(OUT), pagesize=A4, rightMargin=42, leftMargin=42,
                        topMargin=32, bottomMargin=44,
                        title='Fiche de révision - Nios II et VHDL',
                        author='Synthèse à partir des TP et du cours disponibles')
doc.build(story, onFirstPage=footer, onLaterPages=footer)
print(OUT)
