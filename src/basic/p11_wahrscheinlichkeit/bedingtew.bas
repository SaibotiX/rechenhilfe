## name: bedingtew
## gruppe: 19
## syntax: bedingtew(P(A und B),P(B))
## kurz: Bedingte Wahrscheinlichkeit P(A|B) = P(A und B)/P(B)
## param: P(A und B) | Wahrscheinlichkeit von A und B | 0.12
## param: P(B) | Wahrscheinlichkeit der Bedingung B (größer als 0) | 0.3
## beispiel: bedingtew(0.12,0.3)
## hinweis: P(A|B) = Wahrscheinlichkeit von A, wenn B schon eingetreten ist. Für P(B|A) als 2. Wert P(A) eingeben
Define LibPub bedingtew(zzpab,zzpb)=Func
©bedingtew(P(A und B),P(B)): bedingte Wahrscheinlichkeit P(A|B)
Local zzmo
zzmo:=setMode(5,2)
If zzpab<0 or zzpab>1 or zzpb<0 or zzpb>1 Then
Return "Fehler: Wahrscheinlichkeiten müssen zwischen 0 und 1 liegen (z. B. 0.3 oder 30%)"
EndIf
If zzpb=0 Then
Return "Fehler: P(B) darf nicht 0 sein (B tritt nie ein, P(A|B) ist nicht definiert)"
EndIf
If zzpab>zzpb Then
Return "Fehler: widersprüchliche Angaben (P(A und B) darf nicht größer als P(B) sein)"
EndIf
Return zzpab/zzpb
EndFunc
