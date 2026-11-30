================================================================================
WATCH DOGS: LEGION — AUTOMATED SUPER-TOOL FOR TRANSLATORS (SK + CZ)
================================================================================

USAGE IN 3 SIMPLE STEPS (all via a single file: 'Spustit_Super_Nastroj.bat'):

1. INITIAL RUN (Game Extraction):
- Unpack this package into the 'Watch Dogs Legion' game folder (or anywhere else on your PC)
and double-click:
Spustit_Super_Nastroj.bat
- The tool will automatically perform the following:
• Option 1A: Rapid selective extraction of 'oasisstrings.rml' and 8 UI fonts
from 'data_win64\patch.fat' (~2 seconds). 
• Step 2: Extraction of English texts and merging of duplicates (398,967 -> 113,808 lines),
creating the files: original.txt, translated.txt, and localization_mapping.json.

2. TRANSLATION (Step 3):
- Open 'translated.txt' (UTF-8 encoding) in Notepad++, VS Code, or a CAT tool, and translate the text. 
- Do not change the number of lines (113,808) and ensure that all tags ([LF], [CR], %s, %d, [CSS_...]) are preserved. 3. SECOND RUN (SK+CZ fonts + creating a community package):
- Double-click the following file again:
Spustit_Super_Nastroj.bat
- Enter the language code (press Enter for 'svk', or type 'cz'), and the tool will automatically perform the following:
• Step 4A: Integration of all Slovak and Czech characters with diacritics
(40/40 characters: áäčďéěíĺľňóôŕřšťúůýžÁÄČĎÉĚÍĹĽŇÓÔŔŘŠŤÚŮÝŽ) into all 8 font files. 
• Step 5: Compilation of 'svk_loc.bin' / 'cz_loc.bin', configuration of 'dxgi.dll', and creation
of a ready-to-share ZIP package—'WatchDogsLegion_SVK_Preklad.zip' (or the CZ equivalent)—
containing one-click 'Instalovat_SVK.bat' and 'Odinstalovat_SVK.bat' files for players
(end-users do not need Python or any additional tools!).
================================================================================




================================================================================
WATCH DOGS: LEGION — AUTOMATICKÝ SUPER NÁSTROJ PRE PREKLADATEĽOV (SK + CZ)
================================================================================

POUŽITIE V 3 JEDNODUCHÝCH KROKOCH (všetko cez jeden súbor 'Spustit_Super_Nastroj.bat'):

1. PRVÉ SPUSTENIE (Extrakcia z hry):
   - Rozbaľte tento balík do priečinka hry 'Watch Dogs Legion' (alebo kamkoľvek na PC)
     a dvakrát kliknite na:
       Spustit_Super_Nastroj.bat
   - Nástroj automaticky vykoná:
     • Možnosť 1A: Rýchle selektívne rozbalenie 'oasisstrings.rml' a 8 UI fontov
       z 'data_win64\patch.fat' (~2 sekundy).
     • Krok 2: Extrakciu anglických textov a zlúčenie duplicít (398 967 -> 113 808 riadkov)
       a vytvorí: original.txt, translated.txt, localization_mapping.json.

2. PREKLAD (Krok 3):
   - Otvorte 'translated.txt' (UTF-8) v Notepad++ / VS Code / CAT nástroji a preložte texty.
   - Nemeňte počet riadkov (113 808) a zachovajte tagy ([LF], [CR], %s, %d, [CSS_...]).

3. DRUHÉ SPUSTENIE (SK+CZ fonty + vytvorenie balíka pre komunitu):
   - Znova dvakrát kliknite na:
       Spustit_Super_Nastroj.bat
   - Zadajte kód jazyka (Enter = 'svk', prípadne 'cz') a nástroj automaticky vykoná:
     • Postup 4A: Zloženie všetkých slovenských AJ českých znakov s diakritikou
       (40/40 znakov: áäčďéěíĺľňóôŕřšťúůýžÁÄČĎÉĚÍĹĽŇÓÔŔŘŠŤÚŮÝŽ) do všetkých 8 súborov fontov.
     • Krok 5: Kompiláciu 'svk_loc.bin' / 'cz_loc.bin', nastavenie 'dxgi.dll' a vytvorenie
       hotového ZIP balíka na zdieľanie 'WatchDogsLegion_SVK_Preklad.zip' (alebo CZ),
       v ktorom majú hráči 1-klikový 'Instalovat_SVK.bat' a 'Odinstalovat_SVK.bat'
       (koncoví hráči nepotrebujú Python ani žiadne nástroje!).
================================================================================
