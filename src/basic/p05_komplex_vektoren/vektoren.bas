## name: vektoren
## gruppe: 10
## syntax: vektoren(a,b)
## kurz: Zwei Vektoren: Beträge, Skalarprodukt, Winkel, orthogonal, parallel
## param: a | Vektor als Liste, z. B. {1,2,2} | {1,2,2}
## param: b | Vektor als Liste, z. B. {3,4,0} | {3,4,0}
## beispiel: vektoren({1,2,2},{3,4,0})
## hinweis: Bei 3 Komponenten zusätzlich das Vektorprodukt und die Fläche des von a und b aufgespannten Parallelogramms
Define LibPub vektoren(zza,zzb)=Func
©vektoren(a,b): Beträge, a·b, Winkel φ, orthogonal?, parallel?
Local zzmo,zzd,zzi,zzj,zzu,zzv,zzn,zzba,zzbb,zzs,zzo,zzp,zzc,zzq,zzw,zzx,zzt
zzmo:=setMode(2,2)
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
If left(string(zzb),1)/="{" and left(string(zzb),1)/="[" Then
Return "Fehler: b muss ein Vektor sein, z. B. {3,4}"
EndIf
zzd:=dim(zzb)
If getType(zzd)="NUM" Then
zzv:=zzb
Else
If zzd[1]/=1 and zzd[2]/=1 Then
Return "Fehler: b muss ein Vektor sein, z. B. {3,4}"
EndIf
zzv:=newList(zzd[1]*zzd[2])
For zzi,1,zzd[1]
For zzj,1,zzd[2]
zzv[zzi+zzj-1]:=zzb[zzi,zzj]
EndFor
EndFor
EndIf
If dim(zzu)/=dim(zzv) Then
Return "Fehler: a und b müssen gleich viele Komponenten haben"
EndIf
zzn:=dim(zzu)
zzba:=sum(zzu^2)
zzbb:=sum(zzv^2)
zzq:=approx(zzba+zzbb)
If getType(zzq)/="NUM" Then
Return "Fehler: die Komponenten müssen Zahlen sein"
EndIf
If zzba=0 or zzbb=0 Then
Return "Fehler: für den Nullvektor sind Winkel und Lage nicht definiert"
EndIf
zzs:=sum(zzu*zzv)
zzt:=10^(0-12)*abs(approx(sqrt(zzba*zzbb)))
zzp:=true
For zzi,1,zzn-1
For zzj,zzi+1,zzn
If abs(approx(zzu[zzi]*zzv[zzj]-zzu[zzj]*zzv[zzi]))>zzt Then
zzp:=false
EndIf
EndFor
EndFor
zzc:=zzs/sqrt(zzba*zzbb)
zzq:=approx(zzc)
zzo:=false
If zzq>=1 Then
zzw:=0
ElseIf zzq<=0-1 Then
zzw:=180
ElseIf abs(approx(zzs))<=zzt Then
zzw:=90
zzo:=true
ElseIf zzp Then
zzw:=180
If zzq>0 Then
zzw:=0
EndIf
Else
zzw:=approx(arccos(zzc))
EndIf
If zzn=3 Then
zzx:={zzu[2]*zzv[3]-zzu[3]*zzv[2],zzu[3]*zzv[1]-zzu[1]*zzv[3],zzu[1]*zzv[2]-zzu[2]*zzv[1]}
Return ["Betrag |a|",sqrt(zzba);"Betrag |b|",sqrt(zzbb);"Skalarprodukt",zzs;"Winkel φ (°)",zzw;"orthogonal?",zzo;"parallel?",zzp;"Vektorprodukt",string(zzx);"Parallelogramm A",sqrt(sum(zzx^2))]
EndIf
Return ["Betrag |a|",sqrt(zzba);"Betrag |b|",sqrt(zzbb);"Skalarprodukt",zzs;"Winkel φ (°)",zzw;"orthogonal?",zzo;"parallel?",zzp]
EndFunc
