import os
import re
import random
from datetime import datetime
 
import pandas as pd
from psychopy import visual, sound, core, event, gui

# ============================================================
# 1. INDSTILLINGER
# ============================================================

N_BLOCKS = 20           # sæt til 1 når vi tester
N_PARTS = 4             # forsøget deles i så mange dele med pause imellem
FULLSCREEN = True       # sæt til False når vi tester

RUN_TRAINING = True                      # sæt til False for at springe træningen over, når vi tester
TRAINING_IDS = [1, 2, 3, 4, 5, 6, 7, 9]   # sætnings-ID'er (kolonnen "Sentence" i DAST2.csv) til træning
 
BG_COLOR = "grey"
TEXT_COLOR = "white"
TEXT_HEIGHT = 0.05       # tekststørrelse (i forhold til skærmhøjde)
 
KEY_LEFT = "s"           # s, venstre hånd
KEY_RIGHT = "l"          # l, højre hånd
QUIT_KEY = "escape"      # tryk når som helst for at afbryde
 
FIXATION_TIME = 0.5      # sek. med "+" før lyden
MAX_RT = 5.0             # sek. deltageren har til at svare (None = ingen grænse)
 
# Volumen-niveau (1-4) -> PsychoPy-volumen (0.0-1.0).
VOLUME = {1: 0.0028, 2: 0.0045, 3: 0.0071, 4: 0.0112}         
 
# Tekster
TXT_WELCOME = (
    "Velkommen til forsøget\n\n"
    "Du hører en sætning. Bagefter vises en sætning på skærmen.\n\n"
    "Var sætningen den samme som den, du hørte?\n"
    "Tryk  {yes}  for JA    og    {no}  for NEJ\n\n"
    "Svar så hurtigt og præcist som muligt. \n\n"
    "Tryk MELLEMRUM for at starte"
)
TXT_TRAINING_START = (
    "Først får du en kort øvelsesrunde, så du kan lære opgaven at kende.\n\n"
    "Sætningerne bliver enten talt eller hvisket.\n\n"
    "Lydnivueat vil gradvist bliver lavere. Nogle er meget svage – det er meningen.\n\n"
    "Tryk  {yes}  for JA    og    {no}  for NEJ\n\n"
    "Hørte du ingenting, så gæt.\n\n"
    "Tryk MELLEMRUM for at starte øvelsen"
)
TXT_TRAINING_END = (
    "Øvelsen er slut.\n\n"
    "Nu starter selve forsøget.\n\n"
    "Sætninger bliver stadig talt eller hvikset. Samme lydniveuer gør sig gældende.\n\n"
    "Husk:  {yes} = JA    {no} = NEJ\n\n"
    "Hørte du ingenting, så gæt.\n\n"
    "Tryk MELLEMRUM for at starte forsøget"
)
TXT_BREAK = (
    "Pause\n\nDel {done} af {total} er færdig.\n\n"
    "Husk:  {yes} = JA    {no} = NEJ\n\n"
    "Tryk MELLEMRUM, når du er klar"
)
TXT_END = "Forsøget er slut.\n\nTak for din deltagelse!"
 

# ============================================================
# 2. STIMULI OG TRIAL-LISTE (trail-generator)
# ============================================================

df = pd.read_csv("DAST2.csv")

StimulusSet = []
for _, row in df.iterrows():
    sid = int(row["Sentence"])
    
    StimulusSet.append({
        "id": sid,
        "text": row["Words"],
        "incongruent": row["incongruent"],
        "audio": {
            "tale": f"/Users/idabachjokumsen/Documents/3_semester/EM2/Kode/Run/audio/tale/{sid}.mp3",
            "hvisket": f"/Users/idabachjokumsen/Documents/3_semester/EM2/Kode/Run/audio/hvisket/{sid}.mp3"
        }
    })

# --- Del sætningerne i træning og hovedforsøg ---
TrainingSet = [s for s in StimulusSet if s["id"] in TRAINING_IDS]
StimulusSet = [s for s in StimulusSet if s["id"] not in TRAINING_IDS]       

# TJEK: hov, fjernet sætning
missing = set(TRAINING_IDS) - {s["id"] for s in TrainingSet}
if missing:
    raise ValueError(f"Disse træningssætninger findes ikke i DAST2.csv: {sorted(missing)}")


class HviskelegTrial:

    def __init__(self, trial, block, condition, congruent, volume, stemme, target):

        # --- Trial bookkeeping ---
        self.trial = trial            # unique trial number across the whole experiment
        self.block = block            # which block this trial belongs to
        self.condition = condition    # numeric label identifying the condition
        self.congruent = congruent    # True if the testprobe should match the audio probe
        self.volume = volume          # volume of the audio
        self.stemme = stemme          # normal voice or whisper


        # --- Sætning til denne trial ---
        # target er trukket uden tilbagelægning fra den blandede pulje (Pool),
        # Derfor bruges hver sætning højst én gang per deltager.
        self.sample = target["audio"][stemme]                                       # det der afspilles
        self.probe = target["text"] if congruent else target["incongruent"]         # samme sætning som lyden (congruen/TRUE) eller med byttet nøgleord (incongruent/FALSE)


# --- Experiment-level trial generation ---

trial = 1
Data = []

# --- Bland sætningspuljen ÉN gang for hele eksperimentet ---
# Trial nr. 1 får Pool[0], trial nr. 2 får Pool[1] osv., så ingen sætning gentages.
Pool = list(StimulusSet)
random.shuffle(Pool)

# TJEK: har vi nok sætninger?
n_needed = N_BLOCKS * len(VOLUME) * 2 * 2      # blokke × volumen × congruent × stemme
if n_needed > len(Pool):
    raise ValueError(f"For få sætninger: {n_needed} trials, men kun {len(Pool)} sætninger")


for block in range(N_BLOCKS):
    BlockData = []                            # trials belonging to just this block, before shuffling
    condition = 1

    # Fully cross three factors to build every condition within a block:
    for volume in [1, 2, 3, 4]:
        for congruent in [True, False]:
            for stemme in ["tale","hvisket"]:
                BlockData.append( HviskelegTrial(trial, block + 1, condition, congruent, volume, stemme, Pool[trial - 1]))
                trial += 1
                condition += 1

    # Randomize the order of trials within this block so conditions aren't presented
    # in a predictable sequence, then add them to the master trial list.
    # NOTE: trial is numbered before shuffling and therefore does not reflect presentation order
    random.shuffle(BlockData)
    
    Data.extend(BlockData)

#Trial-listen bliver lavet, før ID'et er skrevet ind, så hver deltager får en ny tilfældig liste hver gang, scriptet køres.


# --- Træningstrials (block = 0) ---

TRAINING_VOLUMES = sorted(VOLUME)                                      # alle niveauer
combos = [(c, s) for c in [True, False] for s in ["tale", "hvisket"]]   # de 4 kombinationer - Hver træningssætning får en kombination af congruent × stemme, så alle fire kombinationer forekommer lige ofte.

TrainingData = []
for k, target in enumerate(TrainingSet):
    congruent, stemme = combos[k % len(combos)]                                     # skift mellem de 4 kombinationer
    volume = TRAINING_VOLUMES[k % len(TRAINING_VOLUMES)]                            # skift mellem alle volumenniveauer
    TrainingData.append(HviskelegTrial(k + 1, 0, 0, congruent, volume, stemme, target))
TrainingData.sort(key=lambda t: t.volume, reverse=True)                             # højeste volumen først, så sværhedsgraden stiger gradvist

# ============================================================
# 3. DELTAGER-INFO, SVARTASTER OG DATAFIL
# ============================================================

info = {"Deltager": ""}                             # Felterne i dialogboksen. Nøglen ("Deltager") bliver feltets label, og "" er startværdien (tomt felt).
dlg = gui.DlgFromDict(info, title="Hviskeleg")      # Viser dialogboksen og venter, til der trykkes OK eller Cancel. Det, der skrives, gemmes automatisk i info["Deltager"]

# Hvis forsøgslederen trykker Cancel, afsluttes scriptet med det samme
if not dlg.OK:
    core.quit()

# --- Counterbalancing af svartaster ---
# Tallet i deltager-ID'et bestemmer tasterne: lige nummer (P02, P04 ...) -> JA = S (venstre),
# ulige nummer (P01, P03 ...) -> JA = L (højre). Tildeler vi ID'er fortløbende, bliver fordelingen 50/50.
digits = re.findall(r"\d+", info["Deltager"])
if digits:
    yes_left = int(digits[-1]) % 2 == 0
else:
    yes_left = random.choice([True, False])
 
KEY_YES = KEY_LEFT if yes_left else KEY_RIGHT
KEY_NO = KEY_RIGHT if yes_left else KEY_LEFT

 
os.makedirs("data", exist_ok=True)                                                  # Opretter mappen "data" ved siden af scriptet, hvis den ikke allerede findes
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")                                # Tidsstempel til filnavnet (år-måned-dag_time-minut-sekund), så to kørsler aldrig overskriver hinandens data
datafile = open(f"data/{info['Deltager']}_{timestamp}.tsv", "w", encoding="utf-8")  # Opretter datafilen, fx data/P01_20260930_143512.tsv. "w" = skriv (opretter en ny, tom fil), encoding sikrer, at æ/ø/å gemmes korrekt
 
COLUMNS = ["deltager", "ja_tast", "trial", "block", "condition", "volume", "stemme",  # Kolonnenavnene i datafilen. Rækkefølgen skal passe til "row" i trial-løkken (længere nede i koden)
           "congruent", "sample", "probe", "tast", "svar", "korrekt", "rt"]
datafile.write("\t".join(COLUMNS) + "\n")                                           # Skriver kolonnenavnene som første linje. "\t" = tabulator mellem kolonnerne, "\n" = ny linje
 

# ============================================================
# 4. VINDUE, STIMULUS-OBJEKTER OG TRIAL-FUNKTION
# ============================================================

win = visual.Window(fullscr=FULLSCREEN, color=BG_COLOR, units="height",
                    allowGUI=False)
win.mouseVisible = False
 
message = visual.TextStim(win, text="", color=TEXT_COLOR, height=TEXT_HEIGHT,
                          wrapWidth=1.5)
fixation = visual.TextStim(win, text="+", color=TEXT_COLOR, height=0.1)
 
# Afbryd forsøget når som helst med QUIT_KEY
event.globalKeys.add(key=QUIT_KEY, func=core.quit, name="quit")
 
#Viser en tekst og venter på et tastetryk (mellemrum)
def show_message(text, keys=("space",)):
    message.text = text
    message.draw()
    win.flip()
    event.waitKeys(keyList=list(keys))

clock = core.Clock()              # Stopur til at måle reaktionstid

# Kører én trial (fiksation -> lyd -> probe -> svar) og returnerer svaret (bruges både i træningen og hovedforsøget)
def run_trial(t):
 
    # --- Fixationskors ---
    fixation.draw()
    win.flip()
    core.wait(FIXATION_TIME)
 
    # --- Lyd ---
    snd = sound.Sound(t.sample, volume=VOLUME[t.volume])     # indlæs lydfil med trialens volumen
    win.flip()                                              # blank skærm under lyden
    snd.play()
    core.wait(snd.getDuration())                            # vent, til lyden er færdig
 
    # --- Probe + svar ---
    message.text = t.probe
    message.draw()
    win.flip()                                              # sætningen vises nu
    event.clearEvents()                                     # fjern evt. tidligere tastetryk
    clock.reset()                                           # nulstil stopuret: RT måles herfra
    keys = event.waitKeys(maxWait=MAX_RT, keyList=[KEY_YES, KEY_NO],
                          timeStamped=clock)                # vent på S/L og notér tid
 
    if keys is None:                # intet svar inden for MAX_RT
        tast, svar, rt, korrekt = "", "", "", 0
    else:
        tast, rt = keys[0]          # tasten og reaktionstiden
        svar = True if tast == KEY_YES else False          # oversæt tast til svar (afhænger af deltagerens tastefordeling)
        korrekt = int(svar == t.congruent)                  # korrekt = 1, hvis svaret passer til virkeligheden (JA ved congruent, NEJ ved incongruent)

    return tast, svar, rt, korrekt  # send resultatet tilbage til dér, hvor funktionen blev kaldt


# ============================================================
# 5. KØRSEL
# ============================================================

show_message(TXT_WELCOME.format(yes=KEY_YES.upper(), no=KEY_NO.upper()))


# --- Træning (gemmes ikke i datafilen) ---

if RUN_TRAINING:
    show_message(TXT_TRAINING_START.format(yes=KEY_YES.upper(), no=KEY_NO.upper()))
    for t in TrainingData:
        run_trial(t)
    show_message(TXT_TRAINING_END.format(yes=KEY_YES.upper(), no=KEY_NO.upper()))


# --- Hovedforsøg ---

# Én gennemløbning af løkken = én trial. t er den trial, løkken er nået til lige nu. Det er t, vi bruger til at hente t.sample, t.probe og så videre. i er et løbenummer, der fortæller, hvor i listen (Data) vi er (starter ved 0)
for i, t in enumerate(Data):

    # Selve trialet (fiksation -> lyd -> probe -> svar), se run_trial
    tast, svar, rt, korrekt = run_trial(t)
 
    # Gem data (skrives efter hver trial, så intet går tabt)
    row = [info["Deltager"], KEY_YES, t.trial, t.block, t.condition, t.volume,
           t.stemme, t.congruent, t.sample, t.probe, tast, svar, korrekt, rt]
    datafile.write("\t".join(str(x) for x in row) + "\n")   # skriv rækken til filen
    datafile.flush()
        
    # Pause efter hver del (hver 5. blok ved 20 blokke og 4 dele)
    blocks_per_part = (N_BLOCKS + N_PARTS - 1) // N_PARTS                           # antal blokke per del, rundet op
    is_last_in_block = (i + 1 < len(Data)) and (Data[i + 1].block != t.block)
    if is_last_in_block and t.block % blocks_per_part == 0:
        show_message(TXT_BREAK.format(done=t.block // blocks_per_part, total=N_PARTS,
                                      yes=KEY_YES.upper(), no=KEY_NO.upper()))


# ============================================================
# 6. SLUT
# ============================================================

datafile.close()
message.text = TXT_END
message.draw()
win.flip()
core.wait(3)
win.close()
core.quit()