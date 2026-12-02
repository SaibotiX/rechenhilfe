## name: vbetrag
## gruppe: 10
## syntax: vbetrag(a)
## kurz: Betrag (Länge) eines Vektors
## param: a | Vektor als Liste, z. B. {3,4} | {3,4}
## beispiel: vbetrag({3,4})
Define LibPub vbetrag(zza)=Func
©vbetrag(a): Betrag (Länge) des Vektors a = Wurzel aus a1²+a2²+...
Local zzd,zzi,zzj,zzu
If left(string(zza),1)/="{" and left(string(zza),1)/="[" Then
Return "Fehler: a muss ein Vektor sein, z. B. {3,4}"
EndIf
zzd:=dim(zza)
If getType(zzd)="NUM" Then
zzu:=zza
Else
If zzd[1]/=1 and zzd[2]/=1 Then
Return "Fehler: a muss ein Vektor sein, z. B. {3,4}"
EndIf
zzu:=newList(zzd[1]*zzd[2])
For zzi,1,zzd[1]
For zzj,1,zzd[2]
zzu[zzi+zzj-1]:=zza[zzi,zzj]
EndFor
EndFor
EndIf
Return sqrt(sum(zzu^2))
EndFunc
