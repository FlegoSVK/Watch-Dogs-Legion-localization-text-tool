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
