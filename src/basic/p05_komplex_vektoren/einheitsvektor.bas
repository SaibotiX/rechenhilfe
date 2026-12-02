## name: einheitsvektor
## gruppe: 10
## syntax: einheitsvektor(a)
## kurz: Einheitsvektor a0 in Richtung a (a durch seinen Betrag, Länge 1)
## param: a | Vektor als Liste, z. B. {3,4} | {3,4}
## beispiel: einheitsvektor({3,4})
Define LibPub einheitsvektor(zza)=Func
©einheitsvektor(a): Einheitsvektor a0 = a/|a| (Länge 1, Richtung a)
Local zzd,zzi,zzj,zzu,zzs,zzq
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
zzs:=sum(zzu^2)
zzq:=approx(zzs)
If getType(zzq)="NUM" Then
If zzq=0 Then
Return "Fehler: der Nullvektor hat keinen Einheitsvektor"
EndIf
EndIf
Return zzu/sqrt(zzs)
EndFunc
