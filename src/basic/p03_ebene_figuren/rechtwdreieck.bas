## name: rechtwdreieck
## gruppe: 6
## syntax: rechtwdreieck(a,b,c)
## kurz: Rechtwinkeliges Dreieck (c = Hypotenuse): gesuchte Seite = x
## param: a | Kathete a | 3
## param: b | Kathete b | 4
## param: c | Hypotenuse c | x
## beispiel: rechtwdreieck(3,4,x)
## hinweis: α liegt a gegenüber, β liegt b gegenüber; p liegt bei a (a²=c·p), q bei b
Define LibPub rechtwdreieck(zza,zzb,zzc)=Func
©rechtwdreieck(a,b,c): rechtw. Dreieck, c Hypotenuse; gesuchte Seite = x
Local zzmo,zzu,zzka,zzkb,zzkc,zzwa
zzmo:=setMode(2,2)
zzu:=0
If string(zza)="x" Then
zzu:=zzu+1
EndIf
If string(zzb)="x" Then
zzu:=zzu+1
EndIf
If string(zzc)="x" Then
zzu:=zzu+1
EndIf
If zzu/=1 Then
Return "Fehler: genau eine Seite muss x sein (x darf keinen Wert haben)"
EndIf
zzka:=zza
zzkb:=zzb
zzkc:=zzc
If string(zzc)="x" Then
If approx(zza)<=0 or approx(zzb)<=0 Then
Return "Fehler: Seiten müssen größer als 0 sein"
EndIf
zzkc:=sqrt(zza^2+zzb^2)
ElseIf string(zzb)="x" Then
If approx(zza)<=0 or approx(zzc)<=0 Then
Return "Fehler: Seiten müssen größer als 0 sein"
EndIf
If approx(zza)>=approx(zzc) Then
Return "Fehler: die Hypotenuse c muss länger als die Kathete sein"
EndIf
zzkb:=sqrt(zzc^2-zza^2)
Else
If approx(zzb)<=0 or approx(zzc)<=0 Then
Return "Fehler: Seiten müssen größer als 0 sein"
EndIf
If approx(zzb)>=approx(zzc) Then
Return "Fehler: die Hypotenuse c muss länger als die Kathete sein"
EndIf
zzka:=sqrt(zzc^2-zzb^2)
EndIf
If approx(zzka)<=0 or approx(zzkb)<=0 Then
Return "Fehler: die Hypotenuse c muss länger als die Kathete sein"
EndIf
zzwa:=approx(arctan(zzka/zzkb))
Return ["Kathete a",zzka;"Kathete b",zzkb;"Hypotenuse c",zzkc;"Winkel α (°)",zzwa;"Winkel β (°)",90-zzwa;"Fläche A",zzka*zzkb/2;"Umfang u",zzka+zzkb+zzkc;"Höhe hc",zzka*zzkb/zzkc;"Abschnitt p",zzka^2/zzkc;"Abschnitt q",zzkb^2/zzkc]
EndFunc
