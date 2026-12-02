## name: kpotenz
## gruppe: 9
## syntax: kpotenz(z,n)
## kurz: Potenz z^n einer komplexen Zahl (n ganzzahlig) mit Betrag, Argument
## param: z | komplexe Zahl a+b·i (i als @i oder aus der π-Palette) | 1+@i
## param: n | ganzzahliger Exponent | 10
## beispiel: kpotenz(1+@i,10)
## hinweis: Argument φ ist der Hauptwert zwischen -180° und 180°; n·φ kann sich davon um Vielfache von 360° unterscheiden
Define LibPub kpotenz(zzz,zzn)=Func
©kpotenz(z,n): z^n für ganzzahliges n, dazu Betrag und Argument φ
Local zzmo,zzr,zzq,zzw,zzg,zzk,zzgd,zzgp
zzmo:=setMode(2,1)
zzmo:=setMode(4,2)
zzr:=approx(abs(zzz))
If getType(zzr)/="NUM" Then
Return "Fehler: z muss eine Zahl sein (i als @i oder aus der π-Palette)"
EndIf
zzq:=approx(zzn)
If getType(zzq)/="NUM" Then
Return "Fehler: n muss eine ganze Zahl sein (Wurzeln mit kwurzeln)"
EndIf
If fPart(zzq)/=0 Then
Return "Fehler: n muss eine ganze Zahl sein (Wurzeln mit kwurzeln)"
EndIf
If zzr=0 Then
If zzq<=0 Then
Return "Fehler: 0^n ist nur für n > 0 definiert"
EndIf
Return ["Ergebnis z^n",0;"Betrag r",0;"Argument φ (°)","nicht definiert";"φ (0° bis 360°)","nicht definiert"]
EndIf
zzw:=zzz^zzn
zzg:=approx(angle(zzw))*180/pi
zzk:=round(zzg/15,0)
If abs(zzg-15*zzk)<10^(0-9) Then
zzgd:=15*exact(zzk)
Else
zzgd:=zzg
EndIf
zzgp:=zzgd
If zzgd<0 Then
zzgp:=zzgd+360
EndIf
Return ["Ergebnis z^n",zzw;"Betrag r",abs(zzw);"Argument φ (°)",zzgd;"φ (0° bis 360°)",zzgp]
EndFunc
