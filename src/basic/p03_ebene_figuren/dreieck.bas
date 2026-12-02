## name: dreieck
## gruppe: 8
## syntax: dreieck(a,b,c,α,β,γ)
## kurz: Dreieck lösen: 3 Größen angeben (mind. 1 Seite), die anderen x
## param: a | Seite a (liegt α gegenüber) | 70
## param: b | Seite b (liegt β gegenüber) | 94
## param: c | Seite c (liegt γ gegenüber) | 46
## param: α | Winkel α in Grad (ohne °) | x
## param: β | Winkel β in Grad (ohne °) | x
## param: γ | Winkel γ in Grad (ohne °) | x
## beispiel: dreieck(70,94,46,x,x,x)
## hinweis: Winkel in Grad ohne °-Zeichen. Bei zwei Lösungen (nur SSW) steht Lösung 2 in Spalte 3
Define LibPub dreieck(zzsa,zzsb,zzsc,zzwa,zzwb,zzwc)=Func
©dreieck(a,b,c,α,β,γ): 3 Größen angeben, Rest x; Winkel in Grad
Local zzmo,zzls,zzlw,zzks,zzkw,zznx,zzns,zznw,zzii,zzjj,zzkk,zzmm,zzoo,zzvv,zznl,zzls2,zzlw2,zzpi
Local zza,zzb,zzc,zzd,zze,zzf,zzg,zzh,zzi,zzj,zzk,zzl,zzm,zzn,zzo,zzp,zzq,zzr,zzs,zzt,zzu,zzv,zzw,zzx,zzy,zzz,zz1,zz2
zzmo:=setMode(2,2)
zzpi:="Fehler: Winkel in Grad ohne °-Zeichen eingeben (z.B. 30 statt 30°)"
If string(zzwa)/="x" Then
If inString(string(zzwa),"π")>0 Then
Return zzpi
EndIf
EndIf
If string(zzwb)/="x" Then
If inString(string(zzwb),"π")>0 Then
Return zzpi
EndIf
EndIf
If string(zzwc)/="x" Then
If inString(string(zzwc),"π")>0 Then
Return zzpi
EndIf
EndIf
zzmo:=setMode(5,2)
zzls:={0,0,0}
zzlw:={0,0,0}
zzks:={0,0,0}
zzkw:={0,0,0}
If string(zzsa)/="x" Then
zzls[1]:=zzsa
zzks[1]:=1
EndIf
If string(zzsb)/="x" Then
zzls[2]:=zzsb
zzks[2]:=1
EndIf
If string(zzsc)/="x" Then
zzls[3]:=zzsc
zzks[3]:=1
EndIf
If string(zzwa)/="x" Then
zzlw[1]:=zzwa
zzkw[1]:=1
EndIf
If string(zzwb)/="x" Then
zzlw[2]:=zzwb
zzkw[2]:=1
EndIf
If string(zzwc)/="x" Then
zzlw[3]:=zzwc
zzkw[3]:=1
EndIf
zzns:=sum(zzks)
zznw:=sum(zzkw)
If zzns+zznw/=3 Then
Return "Fehler: genau drei Größen angeben, die anderen drei als x (x darf keinen Wert haben)"
EndIf
If zzns=0 Then
Return "Fehler: mindestens eine Seite angeben (drei Winkel legen die Größe nicht fest)"
EndIf
For zzii,1,3
If zzks[zzii]=1 Then
If zzls[zzii]<=0 Then
Return "Fehler: Seiten müssen größer als 0 sein"
EndIf
EndIf
If zzkw[zzii]=1 Then
If zzlw[zzii]<=0 or zzlw[zzii]>=180 Then
Return "Fehler: Winkel müssen zwischen 0° und 180° liegen (Eingabe in Grad)"
EndIf
EndIf
EndFor
zznx:={2,3,1}
zznl:=1
zzls2:=zzls
zzlw2:=zzlw
If zzns=3 Then
For zzii,1,3
zzjj:=zznx[zzii]
zzkk:=zznx[zzjj]
If zzls[zzii]>zzls[zzjj]+zzls[zzkk] Then
Return "Fehler: kein Dreieck möglich (eine Seite ist länger als die beiden anderen zusammen)"
EndIf
If zzls[zzii]=zzls[zzjj]+zzls[zzkk] Then
Return "Fehler: Dreieck ist entartet (eine Seite ist genau so lang wie die beiden anderen zusammen, Fläche 0)"
EndIf
EndFor
For zzii,1,3
zzjj:=zznx[zzii]
zzkk:=zznx[zzjj]
zzlw[zzii]:=arccos(max(min((zzls[zzjj]^2+zzls[zzkk]^2-zzls[zzii]^2)/(2*zzls[zzjj]*zzls[zzkk]),1),0-1))
EndFor
ElseIf zzns=2 Then
zzkk:=1
zzmm:=1
For zzoo,1,3
If zzks[zzoo]=0 Then
zzkk:=zzoo
EndIf
If zzkw[zzoo]=1 Then
zzmm:=zzoo
EndIf
EndFor
zzii:=zznx[zzkk]
zzjj:=zznx[zzii]
If zzmm=zzkk Then
zzvv:=zzls[zzii]^2+zzls[zzjj]^2-2*zzls[zzii]*zzls[zzjj]*cos(zzlw[zzkk])
If zzvv<=0 Then
Return "Fehler: Dreieck ist entartet (Fläche 0)"
EndIf
zzls[zzkk]:=sqrt(zzvv)
zzlw[zzii]:=arccos(max(min((zzls[zzjj]^2+zzls[zzkk]^2-zzls[zzii]^2)/(2*zzls[zzjj]*zzls[zzkk]),1),0-1))
zzlw[zzjj]:=180-zzlw[zzkk]-zzlw[zzii]
Else
If zzmm=zzii Then
zzoo:=zzjj
Else
zzoo:=zzii
EndIf
If zzls[zzmm]>zzls[zzoo] Then
zzlw[zzoo]:=arcsin(zzls[zzoo]*sin(zzlw[zzmm])/zzls[zzmm])
ElseIf zzls[zzmm]=zzls[zzoo] Then
If zzlw[zzmm]>=90 Then
Return "Fehler: kein Dreieck möglich (zwei Winkel wären mindestens 90°)"
EndIf
zzlw[zzoo]:=zzlw[zzmm]
Else
If zzlw[zzmm]>=90 Then
Return "Fehler: kein Dreieck möglich (dem größten Winkel muss die längste Seite gegenüberliegen)"
EndIf
zzvv:=zzls[zzoo]*sin(zzlw[zzmm])/zzls[zzmm]
If abs(zzvv-1)<=10^(0-12) Then
zzlw[zzoo]:=90
ElseIf zzvv>1 Then
Return "Fehler: kein Dreieck möglich (die Seite gegenüber dem Winkel ist zu kurz)"
Else
zzlw[zzoo]:=arcsin(zzvv)
zznl:=2
EndIf
EndIf
zzlw[zzkk]:=180-zzlw[zzmm]-zzlw[zzoo]
zzls[zzkk]:=zzls[zzmm]*sin(zzlw[zzkk])/sin(zzlw[zzmm])
If zznl=2 Then
zzls2:=zzls
zzlw2:=zzlw
zzlw2[zzoo]:=180-zzlw[zzoo]
zzlw2[zzkk]:=zzlw[zzoo]-zzlw[zzmm]
zzls2[zzkk]:=zzls[zzmm]*sin(zzlw2[zzkk])/sin(zzlw[zzmm])
EndIf
EndIf
Else
zzii:=1
zzkk:=1
For zzoo,1,3
If zzks[zzoo]=1 Then
zzii:=zzoo
EndIf
If zzkw[zzoo]=0 Then
zzkk:=zzoo
EndIf
EndFor
zzlw[zzkk]:=180-sum(zzlw)
If zzlw[zzkk]<=0 Then
Return "Fehler: die Summe der zwei Winkel muss kleiner als 180° sein"
EndIf
zzjj:=zznx[zzii]
zzkk:=zznx[zzjj]
zzls[zzjj]:=zzls[zzii]*sin(zzlw[zzjj])/sin(zzlw[zzii])
zzls[zzkk]:=zzls[zzii]*sin(zzlw[zzkk])/sin(zzlw[zzii])
EndIf
zza:=zzls[1]
zzb:=zzls[2]
zzc:=zzls[3]
zzd:=zzlw[1]
zze:=zzlw[2]
zzf:=zzlw[3]
zzg:=zza*zzb*sin(zzf)/2
If zzg<=0 Then
Return "Fehler: Dreieck ist entartet (Fläche 0)"
EndIf
zzh:=zza+zzb+zzc
zzi:=zza*zzb*zzc/(4*zzg)
zzj:=2*zzg/zzh
zzk:=2*zzg/zza
zzl:=2*zzg/zzb
zzm:=2*zzg/zzc
If zznl=2 Then
zzvv:=zzls2[1]*zzls2[2]*sin(zzlw2[3])/2
If zzvv>0 Then
zzn:=zzls2[1]
zzo:=zzls2[2]
zzp:=zzls2[3]
zzq:=zzlw2[1]
zzr:=zzlw2[2]
zzs:=zzlw2[3]
zzt:=zzvv
zzu:=zzn+zzo+zzp
zzv:=zzn*zzo*zzp/(4*zzt)
zzw:=2*zzt/zzu
zzx:=2*zzt/zzn
zzy:=2*zzt/zzo
zzz:=2*zzt/zzp
zz1:="1 von 2"
zz2:="2 von 2"
Return ["Lösung",zz1,zz2;"a",zza,zzn;"b",zzb,zzo;"c",zzc,zzp;"Winkel α (°)",zzd,zzq;"Winkel β (°)",zze,zzr;"Winkel γ (°)",zzf,zzs;"Fläche A",zzg,zzt;"Umfang u",zzh,zzu;"Umkreis R",zzi,zzv;"Inkreis r",zzj,zzw;"ha",zzk,zzx;"hb",zzl,zzy;"hc",zzm,zzz]
EndIf
EndIf
Return ["a",zza;"b",zzb;"c",zzc;"Winkel α (°)",zzd;"Winkel β (°)",zze;"Winkel γ (°)",zzf;"Fläche A",zzg;"Umfang u",zzh;"Umkreis R",zzi;"Inkreis r",zzj;"ha",zzk;"hb",zzl;"hc",zzm]
EndFunc
