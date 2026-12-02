## name: kausgrad
## gruppe: 9
## syntax: kausgrad(r,φ)
## kurz: Polarform (r; φ) mit φ in Grad umrechnen in a+b·i
## param: r | Betrag (nicht negativ) | 2
## param: φ | Argument in Grad (ohne Gradzeichen eingeben) | 30
## beispiel: kausgrad(2,30)
## hinweis: a = r·cos(φ), b = r·sin(φ); exakt bei Vielfachen von 30° und 45°, sonst dezimal
Define LibPub kausgrad(zzr,zzph)=Func
©kausgrad(r,φ): z = r·(cos φ + i·sin φ), φ in Grad
Local zzmo,zzi,zzq,zzb
zzmo:=setMode(2,2)
zzmo:=setMode(4,2)
zzq:=approx(zzph)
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
