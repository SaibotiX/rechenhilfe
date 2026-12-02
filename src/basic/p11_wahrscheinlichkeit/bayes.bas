## name: bayes
## gruppe: 19
## syntax: bayes(P(A),P(B|A),P(B|nicht A))
## kurz: Satz von Bayes: P(A|B) und totale Wahrscheinlichkeit P(B)
## param: P(A) | Wahrscheinlichkeit von A, z. B. Anteil der Kranken | 0.01
## param: P(B unter A) | Wahrscheinlichkeit von B, wenn A eintritt (z. B. Test positiv bei krank) | 0.95
## param: P(B unter nicht A) | Wahrscheinlichkeit von B, wenn A nicht eintritt (z. B. Test positiv bei gesund) | 0.02
## beispiel: bayes(0.01,0.95,0.02)
## hinweis: P(B) = P(A)·P(B|A) + P(nicht A)·P(B|nicht A) (Nenner der Bayes-Formel); P(A|B) = P(A und B)/P(B)
Define LibPub bayes(zzpa,zzpba,zzpbna)=Func
©bayes(P(A),P(B|A),P(B|nicht A)): Satz von Bayes, P(A|B) und totale W. P(B)
Local zzmo,zzna,zzab,zznb,zzb
zzmo:=setMode(5,2)
If zzpa<0 or zzpa>1 or zzpba<0 or zzpba>1 or zzpbna<0 or zzpbna>1 Then
Return "Fehler: Wahrscheinlichkeiten müssen zwischen 0 und 1 liegen (z. B. 0.3 oder 30%)"
EndIf
zzna:=1-zzpa
zzab:=zzpa*zzpba
zznb:=zzna*zzpbna
zzb:=zzab+zznb
If zzb=0 Then
Return "Fehler: P(B) = 0 (B tritt nie ein), P(A|B) ist nicht definiert"
EndIf
Return ["P(nicht A)",zzna;"P(A und B)",zzab;"P(nicht A und B)",zznb;"P(B) totale W.",zzb;"P(A|B)",zzab/zzb;"P(nicht A|B)",zznb/zzb]
EndFunc
