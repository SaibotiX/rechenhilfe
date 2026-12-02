## name: multiplsatz
## gruppe: 19
## syntax: multiplsatz(P(A),P(B|A),P(A und B))
## kurz: Multiplikationssatz P(A und B) = P(A)·P(B|A), gesuchte Größe als x
## param: P(A) | Wahrscheinlichkeit von A (0 bis 1) | 0.4
## param: P(B unter A) | Wahrscheinlichkeit von B, wenn A eingetreten ist | 0.25
## param: P(A und B) | Wahrscheinlichkeit von A und B | x
## beispiel: multiplsatz(0.4,0.25,x)
## hinweis: A, B unabhängig: P(B|A) = P(B), also P(A und B) = P(A)·P(B). Baumdiagramm: Wahrscheinlichkeiten entlang eines Pfades multiplizieren
Define LibPub multiplsatz(zzpa,zzpba,zzpab)=Func
©multiplsatz(P(A),P(B|A),P(A und B)): P(A und B)=P(A)·P(B|A), gesucht = x
Local zzmo,zzu,zzbad,zza,zzb,zzc,zze
zzmo:=setMode(5,2)
zzu:=0
zzbad:=0
If string(zzpa)="x" Then
zzu:=zzu+1
Else
If zzpa<0 or zzpa>1 Then
zzbad:=1
EndIf
EndIf
If string(zzpba)="x" Then
zzu:=zzu+1
Else
If zzpba<0 or zzpba>1 Then
zzbad:=1
EndIf
EndIf
If string(zzpab)="x" Then
zzu:=zzu+1
Else
If zzpab<0 or zzpab>1 Then
zzbad:=1
EndIf
EndIf
If zzu/=1 Then
Return "Fehler: genau eine Größe muss x sein (x darf keinen Wert haben)"
EndIf
If zzbad=1 Then
Return "Fehler: Wahrscheinlichkeiten müssen zwischen 0 und 1 liegen (z. B. 0.3 oder 30%)"
EndIf
zza:=zzpa
zzb:=zzpba
zzc:=zzpab
If string(zzpab)="x" Then
zzc:=zzpa*zzpba
ElseIf string(zzpa)="x" Then
If zzpba=0 Then
If zzpab=0 Then
Return "Fehler: bei P(B|A) = 0 und P(A und B) = 0 ist P(A) nicht bestimmt"
EndIf
Return "Fehler: widersprüchliche Angaben (bei P(B|A) = 0 muss P(A und B) = 0 sein)"
EndIf
zza:=zzpab/zzpba
Else
If zzpa=0 Then
If zzpab=0 Then
Return "Fehler: bei P(A) = 0 ist P(B|A) nicht definiert"
EndIf
Return "Fehler: widersprüchliche Angaben (bei P(A) = 0 muss P(A und B) = 0 sein)"
EndIf
zzb:=zzpab/zzpa
EndIf
zze:=10^(0-12)
If abs(zza-1)<zze Then
zza:=1
EndIf
If abs(zzb-1)<zze Then
zzb:=1
EndIf
If zza>1 or zzb>1 Then
Return "Fehler: widersprüchliche Angaben (P(A und B) darf nicht größer als P(A) oder P(B|A) sein)"
EndIf
Return ["P(A)",zza;"P(B|A)",zzb;"P(A und B)",zzc]
EndFunc
