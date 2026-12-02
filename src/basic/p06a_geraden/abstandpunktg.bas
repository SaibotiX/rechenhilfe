## name: abstandpunktg
## gruppe: 11
## syntax: abstandpunktg(Q,P,g)
## kurz: Abstand des Punktes Q von der Geraden P+t·g (2D oder 3D)
## param: Q | Punkt, dessen Abstand gesucht ist | {5,0}
## param: P | Punkt der Geraden als Liste | {1,2}
## param: g | Richtungsvektor der Geraden | {3,4}
## beispiel: abstandpunktg({5,0},{1,2},{3,4})
## hinweis: exaktes Ergebnis (Bruch, Wurzel); mit Dezimalpunkt in der Eingabe dezimal
Define LibPub abstandpunktg(zzp,zzp0,zzg)=Func
©abstandpunktg(Q,P,g): Abstand des Punktes Q von der Geraden P+t·g
Local zzdm,zzh,zzi,zzj,zzd,zza,zzm
If getType(zzp)="NUM" Then
Return "Fehler: Q muss ein Punkt sein, z. B. {1,2}"
EndIf
zzdm:=dim(zzp)
If getType(zzdm)/="NUM" Then
If zzdm[1]/=1 and zzdm[2]/=1 Then
Return "Fehler: Q muss ein Punkt sein, z. B. {1,2}"
EndIf
zzh:=newList(zzdm[1]*zzdm[2])
For zzi,1,zzdm[1]
For zzj,1,zzdm[2]
zzh[zzi+zzj-1]:=zzp[zzi,zzj]
EndFor
EndFor
zzp:=zzh
EndIf
If getType(zzp0)="NUM" Then
Return "Fehler: P muss ein Punkt sein, z. B. {1,2}"
EndIf
zzdm:=dim(zzp0)
If getType(zzdm)/="NUM" Then
If zzdm[1]/=1 and zzdm[2]/=1 Then
Return "Fehler: P muss ein Punkt sein, z. B. {1,2}"
EndIf
zzh:=newList(zzdm[1]*zzdm[2])
For zzi,1,zzdm[1]
For zzj,1,zzdm[2]
zzh[zzi+zzj-1]:=zzp0[zzi,zzj]
EndFor
EndFor
zzp0:=zzh
EndIf
If getType(zzg)="NUM" Then
Return "Fehler: g muss ein Vektor sein, z. B. {3,4}"
EndIf
zzdm:=dim(zzg)
If getType(zzdm)/="NUM" Then
If zzdm[1]/=1 and zzdm[2]/=1 Then
Return "Fehler: g muss ein Vektor sein, z. B. {3,4}"
EndIf
zzh:=newList(zzdm[1]*zzdm[2])
For zzi,1,zzdm[1]
For zzj,1,zzdm[2]
zzh[zzi+zzj-1]:=zzg[zzi,zzj]
EndFor
EndFor
zzg:=zzh
EndIf
zzi:=dim(zzp)
If dim(zzp0)/=zzi or dim(zzg)/=zzi Then
Return "Fehler: Q, P und g brauchen gleich viele Koordinaten (2 oder 3)"
EndIf
If zzi/=2 and zzi/=3 Then
Return "Fehler: nur 2 oder 3 Koordinaten möglich"
EndIf
zzd:=zzp-zzp0
zza:=zzg
If zzi=2 Then
zzd:=augment(zzd,{0})
zza:=augment(zza,{0})
EndIf
If dotP(zza,zza)=0 Then
Return "Fehler: der Richtungsvektor darf nicht der Nullvektor sein"
EndIf
zzm:=crossP(zzd,zza)
Return sqrt(dotP(zzm,zzm)/dotP(zza,zza))
EndFunc
