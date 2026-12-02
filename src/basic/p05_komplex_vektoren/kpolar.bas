## name: kpolar
## gruppe: 9
## syntax: kpolar(z)
## kurz: Komplexe Zahl z = a+b·i in Polarform: Betrag r und Argument φ
## param: z | komplexe Zahl a+b·i (i als @i oder aus der π-Palette) | 3+4*@i
## beispiel: kpolar(3+4*@i)
## hinweis: Argument φ ist der Hauptwert zwischen -180° und 180°; die Zeile φ (0° bis 360°) zeigt denselben Winkel positiv gezählt
Define LibPub kpolar(zzz)=Func
©kpolar(z): Polarform von z=a+b·i: Realteil a, Imaginärteil b, r, φ
Local zzmo,zzr,zzg,zzk,zzgd,zzgp,zzgr
zzmo:=setMode(2,1)
zzmo:=setMode(4,2)
zzr:=approx(abs(zzz))
If getType(zzr)/="NUM" Then
Return "Fehler: z muss eine Zahl sein (i als @i oder aus der π-Palette)"
EndIf
If zzr=0 Then
Return "Fehler: z = 0 hat kein Argument φ (Betrag r = 0)"
EndIf
zzgr:=approx(angle(zzz))
zzg:=zzgr*180/pi
zzk:=round(zzg/15,0)
If abs(zzg-15*zzk)<10^(0-9) Then
zzgd:=15*exact(zzk)
zzgr:=exact(zzk)*pi/12
Else
zzgd:=zzg
EndIf
zzgp:=zzgd
If zzgd<0 Then
zzgp:=zzgd+360
EndIf
Return ["Realteil a",real(zzz);"Imaginärteil b",imag(zzz);"Betrag r",abs(zzz);"Argument φ (°)",zzgd;"φ (0° bis 360°)",zzgp;"Argument φ (rad)",zzgr]
EndFunc
