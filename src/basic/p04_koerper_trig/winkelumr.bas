## name: winkelumr
## gruppe: 8
## syntax: winkelumr(w,von,nach)
## kurz: Winkel umrechnen zwischen Grad (°), Bogenmaß (rad) und Gon
## param: w | Winkel | 45
## param: von | gegebene Einheit als Text in Anführungszeichen: grad, rad oder gon | "grad"
## param: nach | gesuchte Einheit als Text in Anführungszeichen: grad, rad oder gon | "gon"
## beispiel: winkelumr(45,"grad","gon")
## hinweis: grad = Gradmaß (Vollwinkel 360°), rad = Bogenmaß (2·π), gon = Rechnermodus GRAD (Vollwinkel 400 gon)
Define LibPub winkelumr(zzw,zzvon,zznach)=Func
©winkelumr(w,von,nach): Winkel umrechnen zwischen grad, rad und gon
Local zzcv,zzcn,zzfl
If when(zzvon="rad",1,0,2)=2 or when(zznach="rad",1,0,2)=2 Then
Return "Fehler: Einheit als Text in Anführungszeichen angeben: grad, rad oder gon"
EndIf
zzcv:=0
If zzvon="grad" or zzvon="Grad" or zzvon="deg" or zzvon="°" Then
zzcv:=1
ElseIf zzvon="rad" or zzvon="Rad" Then
zzcv:=2
ElseIf zzvon="gon" or zzvon="Gon" Then
zzcv:=3
EndIf
zzcn:=0
If zznach="grad" or zznach="Grad" or zznach="deg" or zznach="°" Then
zzcn:=1
ElseIf zznach="rad" or zznach="Rad" Then
zzcn:=2
ElseIf zznach="gon" or zznach="Gon" Then
zzcn:=3
EndIf
If zzcv=0 or zzcn=0 Then
Return "Fehler: unbekannte Einheit (erlaubt sind grad, rad und gon)"
EndIf
zzfl:={360,2*pi,400}
Return zzw*zzfl[zzcn]/zzfl[zzcv]
EndFunc
