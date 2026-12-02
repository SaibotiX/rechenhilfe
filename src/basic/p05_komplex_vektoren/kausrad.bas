## name: kausrad
## gruppe: 9
## syntax: kausrad(r,φ)
## kurz: Polarform r·e^(i·φ) mit φ im Bogenmaß umrechnen in a+b·i
## param: r | Betrag (nicht negativ) | 2
## param: φ | Argument im Bogenmaß (rad) | pi/3
## beispiel: kausrad(2,pi/3)
## hinweis: a = r·cos(φ), b = r·sin(φ); exakt bei Vielfachen von π/6 und π/4, sonst dezimal
Define LibPub kausrad(zzr,zzph)=Func
©kausrad(r,φ): z = r·(cos φ + i·sin φ), φ im Bogenmaß
Local zzmo,zzi,zzq,zzb
zzmo:=setMode(2,1)
zzmo:=setMode(4,2)
zzq:=approx(zzph*180/pi)
zzb:=approx(zzr)
If getType(zzq)/="NUM" or getType(zzb)/="NUM" Then
Return "Fehler: r und φ müssen Zahlen sein"
EndIf
If zzb<0 Then
Return "Fehler: der Betrag r darf nicht negativ sein"
EndIf
zzi:=sqrt(0-1)
If mod(zzq,30)=0 or mod(zzq,45)=0 Then
Return zzr*(cos(zzph)+zzi*sin(zzph))
EndIf
Return approx(zzr*(cos(zzph)+zzi*sin(zzph)))
EndFunc
