## name: normalvektor
## gruppe: 10
## syntax: normalvektor(a)
## kurz: Normalvektor n = (-a2, a1) zu a = (a1, a2) in der Ebene
## param: a | Vektor in der Ebene als Liste, z. B. {3,4} | {3,4}
## beispiel: normalvektor({3,4})
## hinweis: Jedes Vielfache k·n (k nicht 0) ist ebenfalls ein Normalvektor, z. B. (a2, -a1)
Define LibPub normalvektor(zza)=Func
©normalvektor(a): Normalvektor (-a2, a1) zu a = (a1, a2) in der Ebene
Local zzd,zzi,zzj,zzu,zzs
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
If dim(zzu)/=2 Then
Return "Fehler: nur für Vektoren mit 2 Komponenten (Ebene)"
EndIf
zzs:=approx(zzu[1]^2+zzu[2]^2)
If getType(zzs)="NUM" Then
If zzs=0 Then
Return "Fehler: der Nullvektor hat keinen Normalvektor"
EndIf
EndIf
Return {0-zzu[2],zzu[1]}
EndFunc
