## name: verdkette
## gruppe: 25
## syntax: verdkette(c0,F)
## kurz: Mehrere Verdünnungen nacheinander: Gesamtfaktor und Konzentrationen
## param: c0 | Konzentration der Ausgangslösung | 2
## param: F | Liste der Verdünnungsfaktoren der einzelnen Schritte | {400,10}
## beispiel: verdkette(2,{400,10})
## hinweis: Gesamtfaktor = Produkt der Faktoren. Die letzte Zeile zeigt die Konzentration nach jedem Schritt
Define LibPub verdkette(zzc0,zzfl)=Func
©verdkette(c0,F): Verdünnungsreihe mit Faktorliste F, z. B. {400,10}
Local zzn,zzi,zzf,zzc,zzl,zzq,zzdz
If left(string(zzfl),1)/="{" Then
Return "Fehler: F als Liste eingeben, z. B. {10} oder {400,10}"
EndIf
zzn:=dim(zzfl)
If zzn<1 Then
Return "Fehler: die Liste der Verdünnungsfaktoren ist leer"
EndIf
If zzc0<0 Then
Return "Fehler: die Konzentration c0 darf nicht negativ sein"
EndIf
zzf:=1
zzl:={0}
zzdz:=0
For zzi,1,zzn
If zzfl[zzi]<1 Then
Return "Fehler: jeder Verdünnungsfaktor muss mindestens 1 sein"
EndIf
zzf:=zzf*zzfl[zzi]
zzq:=zzc0/zzf
If getType(zzq)="NUM" Then
If fPart(zzq)/=0 Then
zzdz:=1
EndIf
EndIf
If zzi=1 Then
zzl:={zzq}
Else
zzl:=augment(zzl,{zzq})
EndIf
EndFor
If zzdz=1 Then
zzl:=approx(zzl)
EndIf
zzc:=zzl[zzn]
If getType(zzf)="NUM" Then
If fPart(zzf)/=0 Then
zzf:=approx(zzf)
EndIf
EndIf
Return ["Gesamtfaktor F",zzf;"Konz. am Ende",zzc;"Konz. je Schritt",string(zzl)]
EndFunc
