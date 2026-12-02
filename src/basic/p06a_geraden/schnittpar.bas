## name: schnittpar
## gruppe: 11
## syntax: schnittpar(P1,g1,P2,g2)
## kurz: Lage von X=P1+t·g1 und X=P2+s·g2 (2D/3D): Schnittpunkt, t, s
## param: P1 | Punkt der 1. Geraden als Liste | {1,0,-2}
## param: g1 | Richtungsvektor der 1. Geraden | {2,-1,3}
## param: P2 | Punkt der 2. Geraden als Liste | {4,-7,-3}
## param: g2 | Richtungsvektor der 2. Geraden | {1,5,7}
## beispiel: schnittpar({1,0,-2},{2,-1,3},{4,-7,-3},{1,5,7})
## hinweis: Ohne Schnittpunkt: Text parallel, identisch oder windschief; Winkel spitz
Define LibPub schnittpar(zzp1,zzg1,zzp2,zzg2)=Func
©schnittpar(P1,g1,P2,g2): Schnitt von X=P1+t·g1 und X=P2+s·g2
Local zzmo,zzdm,zzh,zzi,zzj,zza,zzb,zzd,zzaa,zzbb,zzdd,zzn,zznn,zzm,zzv,zzt,zzs,zzsk,zzw,zzq,zzsc,zzk
zzmo:=setMode(2,2)
If getType(zzp1)="NUM" Then
Return "Fehler: P1 muss ein Punkt sein, z. B. {1,2}"
EndIf
zzdm:=dim(zzp1)
If getType(zzdm)/="NUM" Then
If zzdm[1]/=1 and zzdm[2]/=1 Then
Return "Fehler: P1 muss ein Punkt sein, z. B. {1,2}"
EndIf
zzh:=newList(zzdm[1]*zzdm[2])
For zzi,1,zzdm[1]
For zzj,1,zzdm[2]
zzh[zzi+zzj-1]:=zzp1[zzi,zzj]
EndFor
EndFor
zzp1:=zzh
EndIf
If getType(zzg1)="NUM" Then
Return "Fehler: g1 muss ein Vektor sein, z. B. {3,4}"
EndIf
zzdm:=dim(zzg1)
If getType(zzdm)/="NUM" Then
If zzdm[1]/=1 and zzdm[2]/=1 Then
Return "Fehler: g1 muss ein Vektor sein, z. B. {3,4}"
EndIf
zzh:=newList(zzdm[1]*zzdm[2])
For zzi,1,zzdm[1]
For zzj,1,zzdm[2]
zzh[zzi+zzj-1]:=zzg1[zzi,zzj]
EndFor
EndFor
zzg1:=zzh
EndIf
If getType(zzp2)="NUM" Then
Return "Fehler: P2 muss ein Punkt sein, z. B. {1,2}"
EndIf
zzdm:=dim(zzp2)
If getType(zzdm)/="NUM" Then
If zzdm[1]/=1 and zzdm[2]/=1 Then
Return "Fehler: P2 muss ein Punkt sein, z. B. {1,2}"
EndIf
zzh:=newList(zzdm[1]*zzdm[2])
For zzi,1,zzdm[1]
For zzj,1,zzdm[2]
zzh[zzi+zzj-1]:=zzp2[zzi,zzj]
EndFor
EndFor
zzp2:=zzh
EndIf
If getType(zzg2)="NUM" Then
Return "Fehler: g2 muss ein Vektor sein, z. B. {3,4}"
EndIf
zzdm:=dim(zzg2)
If getType(zzdm)/="NUM" Then
If zzdm[1]/=1 and zzdm[2]/=1 Then
Return "Fehler: g2 muss ein Vektor sein, z. B. {3,4}"
EndIf
zzh:=newList(zzdm[1]*zzdm[2])
For zzi,1,zzdm[1]
For zzj,1,zzdm[2]
zzh[zzi+zzj-1]:=zzg2[zzi,zzj]
EndFor
EndFor
zzg2:=zzh
EndIf
zzi:=dim(zzp1)
If dim(zzg1)/=zzi or dim(zzp2)/=zzi or dim(zzg2)/=zzi Then
Return "Fehler: P1, g1, P2, g2 brauchen gleich viele Koordinaten (2 oder 3)"
EndIf
If zzi/=2 and zzi/=3 Then
Return "Fehler: nur 2 oder 3 Koordinaten möglich"
EndIf
zza:=zzg1
zzb:=zzg2
zzd:=zzp2-zzp1
If zzi=2 Then
zza:=augment(zza,{0})
zzb:=augment(zzb,{0})
zzd:=augment(zzd,{0})
EndIf
zzaa:=dotP(zza,zza)
zzbb:=dotP(zzb,zzb)
zzdd:=dotP(zzd,zzd)
If zzaa=0 or zzbb=0 Then
Return "Fehler: ein Richtungsvektor darf nicht der Nullvektor sein"
EndIf
zzsc:=dotP(zzp1,zzp1)+dotP(zzp2,zzp2)+zzdd
zzn:=crossP(zza,zzb)
zznn:=dotP(zzn,zzn)
zzk:=0
If getType(zznn)="NUM" and inString(string(zznn),".")=0 Then
If zznn=0 Then
zzk:=1
EndIf
ElseIf zznn<=10^(0-20)*zzaa*zzbb Then
zzk:=1
EndIf
If zzk=1 Then
zzm:=crossP(zzd,zza)
zzq:=dotP(zzm,zzm)
zzk:=0
If getType(zzq)="NUM" and inString(string(zzq),".")=0 Then
If zzq=0 Then
zzk:=1
EndIf
ElseIf zzq<=10^(0-24)*zzsc*zzaa Then
zzk:=1
EndIf
If zzk=1 Then
Return "identisch (unendlich viele gemeinsame Punkte)"
EndIf
Return "parallel (kein Schnittpunkt)"
EndIf
zzv:=dotP(zzd,zzn)
zzk:=0
If getType(zzv)="NUM" and inString(string(zzv),".")=0 Then
If zzv/=0 Then
zzk:=1
EndIf
ElseIf zzv^2>10^(0-24)*zzsc*zznn Then
zzk:=1
EndIf
If zzk=1 Then
Return "windschief (kein Schnittpunkt)"
EndIf
zzt:=dotP(crossP(zzd,zzb),zzn)/zznn
zzs:=dotP(crossP(zzd,zza),zzn)/zznn
zzsk:=dotP(zza,zzb)
If zzsk=0 Then
zzw:=90
Else
zzw:=approx(arctan(sqrt(zznn)/abs(zzsk)))
EndIf
Return ["Schnittpunkt",string(zzp1+zzt*zzg1);"t (Gerade 1)",zzt;"s (Gerade 2)",zzs;"Schnittwinkel(°)",zzw]
EndFunc
