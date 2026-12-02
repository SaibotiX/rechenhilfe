## name: schnittpunkt
## gruppe: 11
## syntax: schnittpunkt(k1,d1,k2,d2)
## kurz: Schnittpunkt und Schnittwinkel von y=k1·x+d1 und y=k2·x+d2
## param: k1 | Steigung der 1. Geraden | -2/3
## param: d1 | Abschnitt der 1. Geraden | 4
## param: k2 | Steigung der 2. Geraden | 1
## param: d2 | Abschnitt der 2. Geraden | -1
## beispiel: schnittpunkt(-2/3,4,1,-1)
## hinweis: Schnittwinkel = spitzer Winkel (0° bis 90°); sonst Text parallel/identisch
Define LibPub schnittpunkt(zzk1,zzd1,zzk2,zzd2)=Func
©schnittpunkt(k1,d1,k2,d2): Schnitt von y=k1·x+d1 und y=k2·x+d2
Local zzmo,zzx,zzy,zzn,zzw
zzmo:=setMode(2,2)
If zzk1=zzk2 Then
If zzd1=zzd2 Then
Return "identisch (unendlich viele gemeinsame Punkte)"
EndIf
Return "parallel (kein Schnittpunkt)"
EndIf
zzx:=(zzd2-zzd1)/(zzk1-zzk2)
zzy:=zzk1*zzx+zzd1
zzn:=1+zzk1*zzk2
If zzn=0 Then
zzw:=90
Else
zzw:=approx(arctan(abs((zzk1-zzk2)/zzn)))
EndIf
Return ["Schnittpunkt x",zzx;"Schnittpunkt y",zzy;"Schnittwinkel(°)",zzw]
EndFunc
