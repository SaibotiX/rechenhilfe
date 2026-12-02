## name: additionssatz
## gruppe: 19
## syntax: additionssatz(P(A),P(B),P(A und B),P(A oder B))
## kurz: Additionssatz P(A oder B) = P(A)+P(B)−P(A und B), gesucht = x
## param: P(A) | Wahrscheinlichkeit von A (0 bis 1) | 0.4
## param: P(B) | Wahrscheinlichkeit von B (0 bis 1) | 0.5
## param: P(A und B) | A und B treten beide ein; bei unvereinbaren Ereignissen 0 | 0.2
## param: P(A oder B) | mindestens eines von A und B tritt ein | x
## beispiel: additionssatz(0.4,0.5,0.2,x)
## hinweis: Wahrscheinlichkeiten als Dezimalzahl (0.3), Bruch (3/10) oder mit % (30%) eingeben. A, B unvereinbar: P(A und B) = 0
Define LibPub additionssatz(zzpa,zzpb,zzpab,zzpvb)=Func
©additionssatz(P(A),P(B),P(A und B),P(A oder B)): Additionssatz, gesucht = x
Local zzmo,zzu,zzbad,zza,zzb,zzc,zzd,zze,zzl,zzi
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
If string(zzpb)="x" Then
zzu:=zzu+1
Else
If zzpb<0 or zzpb>1 Then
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
If string(zzpvb)="x" Then
zzu:=zzu+1
Else
If zzpvb<0 or zzpvb>1 Then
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
zzb:=zzpb
zzc:=zzpab
zzd:=zzpvb
If string(zzpvb)="x" Then
zzd:=zzpa+zzpb-zzpab
ElseIf string(zzpab)="x" Then
zzc:=zzpa+zzpb-zzpvb
ElseIf string(zzpa)="x" Then
zza:=zzpvb-zzpb+zzpab
Else
zzb:=zzpvb-zzpa+zzpab
EndIf
zze:=10^(0-12)
zzl:={zza,zzb,zzc,zzd}
For zzi,1,4
If abs(zzl[zzi])<zze Then
zzl[zzi]:=0
ElseIf abs(zzl[zzi]-1)<zze Then
zzl[zzi]:=1
EndIf
EndFor
zza:=zzl[1]
zzb:=zzl[2]
zzc:=zzl[3]
zzd:=zzl[4]
If zza<0 or zza>1 or zzb<0 or zzb>1 or zzc<0 or zzd>1 Then
Return "Fehler: widersprüchliche Angaben (Ergebnis liegt nicht zwischen 0 und 1)"
EndIf
If zzc>zza+zze or zzc>zzb+zze Then
Return "Fehler: widersprüchliche Angaben (P(A und B) darf nicht größer als P(A) oder P(B) sein)"
EndIf
Return ["P(A)",zza;"P(B)",zzb;"P(A und B)",zzc;"P(A oder B)",zzd]
EndFunc
