## name: punktaufgerade
## gruppe: 11
## syntax: punktaufgerade(X,P,g)
## kurz: Punktprobe: liegt X auf der Geraden P+t·g? (true/false)
## param: X | zu prüfender Punkt als Liste | {7,10}
## param: P | Punkt der Geraden als Liste | {1,2}
## param: g | Richtungsvektor der Geraden | {3,4}
## beispiel: punktaufgerade({7,10},{1,2},{3,4})
## hinweis: Punkte und Vektoren als Liste {1,2} oder {1,2,3} eingeben
Define LibPub punktaufgerade(zzp,zzp0,zzg)=Func
©punktaufgerade(X,P,g): liegt X auf der Geraden P+t·g? (true/false)
Local zzdm,zzh,zzi,zzj,zzd,zza,zzm,zzq
If getType(zzp)="NUM" Then
Return "Fehler: X muss ein Punkt sein, z. B. {1,2}"
EndIf
zzdm:=dim(zzp)
If getType(zzdm)/="NUM" Then
If zzdm[1]/=1 and zzdm[2]/=1 Then
Return "Fehler: X muss ein Punkt sein, z. B. {1,2}"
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
Return "Fehler: X, P und g brauchen gleich viele Koordinaten (2 oder 3)"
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
zzq:=dotP(zzm,zzm)
If getType(zzq)="NUM" and inString(string(zzq),".")=0 Then
If zzq=0 Then
Return true
EndIf
Return false
EndIf
If zzq<=10^(0-24)*(dotP(zzp,zzp)+dotP(zzp0,zzp0)+dotP(zzd,zzd))*dotP(zza,zza) Then
Return true
EndIf
Return false
EndFunc
