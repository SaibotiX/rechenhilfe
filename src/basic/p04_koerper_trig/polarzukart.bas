## name: polarzukart
## gruppe: 26
## syntax: polarzukart(r,φ)
## kurz: Polarkoordinaten (r, φ im Bogenmaß) in kartesische x, y
## param: r | Abstand vom Ursprung | 2
## param: φ | Winkel zur positiven x-Achse im Bogenmaß | -pi/6
## beispiel: polarzukart(2,-pi/6)
## hinweis: φ im Bogenmaß (Grad vorher mit gradzurad umrechnen)
Define LibPub polarzukart(zzr,zzph)=Func
©polarzukart(r,φ): x=r·cos(φ), y=r·sin(φ), φ im Bogenmaß
Local zzmo,zzq,zzex,zzw,zzxk,zzyk
zzmo:=setMode(2,1)
If approx(zzr)<0 Then
Return "Fehler: r darf nicht negativ sein"
EndIf
zzq:=zzph*12/pi
zzex:=0
If getType(zzq)="NUM" Then
If mod(zzq,2)=0 or mod(zzq,3)=0 Then
zzex:=1
EndIf
EndIf
If zzex=1 Then
zzw:=mod(zzq,24)*pi/12
zzxk:=zzr*cos(zzw)
zzyk:=zzr*sin(zzw)
Else
zzxk:=approx(zzr*cos(zzph))
zzyk:=approx(zzr*sin(zzph))
EndIf
Return ["x",zzxk;"y",zzyk]
EndFunc
