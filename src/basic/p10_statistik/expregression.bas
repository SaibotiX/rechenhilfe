## name: expregression
## gruppe: 29
## syntax: expregression(xliste,yliste)
## kurz: Exponentielle Regression y = a·e^(μ·x) (Gerade ln y = ln a + μ·x)
## param: xliste | x-Werte als Liste | {0,10,20,24}
## param: yliste | y-Werte als Liste (alle > 0) | {0.4,1.6156,6.5254,11.4057}
## beispiel: expregression({0,10,20,24},{0.4,1.6156,6.5254,11.4057})
## hinweis: Gerade durch (x, ln y): ln y = ln a + μ·x. μ > 0 Wachstum, μ < 0 Abnahme. Bei 2 Punkten exakt durch beide
Define LibPub expregression(zzx,zzy)=Func
©expregression(xliste,yliste): y = a·e^(μ·x) durch Regression von ln(y)
Local zzmo,zzn,zzi,zzv,zzl,zzmx,zzmy,zzsx,zzxy,zzk,zzd,zza,zzq,zzr
zzmo:=setMode(5,2)
If getType(zzx)="NUM" Then
Return "Fehler: die x-Werte müssen eine Liste sein, z. B. {1,2,3}"
EndIf
zzn:=dim(zzx)
If getType(zzn)/="NUM" Then
Return "Fehler: die x-Werte müssen eine Liste sein, z. B. {1,2,3}"
EndIf
If getType(zzy)="NUM" Then
Return "Fehler: die y-Werte müssen eine Liste sein, z. B. {1,2,3}"
EndIf
zzv:=dim(zzy)
If getType(zzv)/="NUM" Then
Return "Fehler: die y-Werte müssen eine Liste sein, z. B. {1,2,3}"
EndIf
If zzv/=zzn Then
Return "Fehler: x-Liste und y-Liste müssen gleich lang sein"
EndIf
If zzn<2 Then
Return "Fehler: mindestens 2 Wertepaare nötig"
EndIf
For zzi,1,zzn
zzv:=approx(zzx[zzi])
If getType(zzv)/="NUM" Then
Return "Fehler: die x-Werte dürfen nur reelle Zahlen enthalten"
ElseIf imag(zzv)/=0 Then
Return "Fehler: die x-Werte dürfen nur reelle Zahlen enthalten"
EndIf
zzv:=approx(zzy[zzi])
If getType(zzv)/="NUM" Then
Return "Fehler: die y-Werte dürfen nur reelle Zahlen enthalten"
ElseIf imag(zzv)/=0 Then
Return "Fehler: die y-Werte dürfen nur reelle Zahlen enthalten"
ElseIf zzv<=0 Then
Return "Fehler: alle y-Werte müssen größer als 0 sein (ln y)"
EndIf
EndFor
If max(zzx)=min(zzx) Then
Return "Fehler: alle x-Werte sind gleich, es gibt keine Regression"
EndIf
zzl:=ln(zzy)
zzmx:=sum(zzx)/zzn
zzmy:=sum(zzl)/zzn
If max(zzy)=min(zzy) Then
zzmy:=zzl[1]
EndIf
zzsx:=sum((zzx-zzmx)^2)
zzxy:=sum((zzx-zzmx)*(zzl-zzmy))
zzk:=zzxy/zzsx
zzd:=zzmy-zzk*zzmx
zza:=exp(zzd)
zzq:=exp(zzk)
If max(zzy)=min(zzy) Then
Return ["a = y(0)",zza;"μ",zzk;"q = e^μ",zzq;"r (x und ln y)","nicht definiert (alle y gleich)"]
EndIf
zzr:=zzxy/sqrt(zzsx*sum((zzl-zzmy)^2))
If zzr>1 Then
zzr:=1
ElseIf zzr<0-1 Then
zzr:=0-1
EndIf
If zzk>0 Then
Return ["a = y(0)",zza;"μ",zzk;"q = e^μ",zzq;"r (x und ln y)",zzr;"Verdopplungszeit",ln(2)/zzk]
ElseIf zzk<0 Then
Return ["a = y(0)",zza;"μ",zzk;"q = e^μ",zzq;"r (x und ln y)",zzr;"Halbwertszeit",ln(2)/(0-zzk)]
EndIf
Return ["a = y(0)",zza;"μ",zzk;"q = e^μ",zzq;"r (x und ln y)",zzr]
EndFunc
