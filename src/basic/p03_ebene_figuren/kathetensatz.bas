## name: kathetensatz
## gruppe: 6
## syntax: kathetensatz(a,c,p)
## kurz: Kathetensatz a²=c·p im rechtwinkeligen Dreieck: gesuchte Größe = x
## param: a | Kathete a | 3
## param: c | Hypotenuse c | 5
## param: p | Hypotenusenabschnitt p (bei Kathete a) | x
## beispiel: kathetensatz(3,5,x)
## hinweis: Gilt genauso für b²=c·q: dann b statt a und q statt p eingeben
Define LibPub kathetensatz(zza,zzc,zzp)=Func
©kathetensatz(a,c,p): Kathetensatz a²=c·p; gesuchte Größe = x
Local zzu,zzka,zzkc,zzkp,zzkq
zzu:=0
If string(zza)="x" Then
zzu:=zzu+1
EndIf
If string(zzc)="x" Then
zzu:=zzu+1
EndIf
If string(zzp)="x" Then
zzu:=zzu+1
EndIf
If zzu/=1 Then
Return "Fehler: genau eine Größe muss x sein (x darf keinen Wert haben)"
EndIf
zzka:=zza
zzkc:=zzc
zzkp:=zzp
If string(zzp)="x" Then
If approx(zza)<=0 or approx(zzc)<=0 Then
Return "Fehler: alle gegebenen Größen müssen größer als 0 sein"
EndIf
If approx(zza)>=approx(zzc) Then
Return "Fehler: die Kathete a muss kürzer als die Hypotenuse c sein"
EndIf
zzkp:=zza^2/zzc
ElseIf string(zza)="x" Then
If approx(zzc)<=0 or approx(zzp)<=0 Then
Return "Fehler: alle gegebenen Größen müssen größer als 0 sein"
EndIf
If approx(zzp)>=approx(zzc) Then
Return "Fehler: der Abschnitt p muss kürzer als die Hypotenuse c sein"
EndIf
zzka:=sqrt(zzc*zzp)
Else
If approx(zza)<=0 or approx(zzp)<=0 Then
Return "Fehler: alle gegebenen Größen müssen größer als 0 sein"
EndIf
If approx(zzp)>=approx(zza) Then
Return "Fehler: der Abschnitt p muss kürzer als die Kathete a sein"
EndIf
zzkc:=zza^2/zzp
EndIf
zzkq:=zzkc-zzkp
Return ["Kathete a",zzka;"Hypotenuse c",zzkc;"Abschnitt p",zzkp;"Abschnitt q",zzkq;"Kathete b",sqrt(zzkc*zzkq);"Höhe hc",sqrt(zzkp*zzkq);"Fläche A",zzka*sqrt(zzkc*zzkq)/2]
EndFunc
