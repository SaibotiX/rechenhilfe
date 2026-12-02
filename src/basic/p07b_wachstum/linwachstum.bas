## name: linwachstum
## gruppe: 15
## syntax: linwachstum(N0,k,t,Nt)
## kurz: Lineares Wachstum N(t)=N0+k·t (k<0: Abnahme), gesuchte Größe als x
## param: N0 | Bestand zur Zeit t=0 (z. B. Einstellgewicht G0) | 30
## param: k | Änderung pro Zeiteinheit (negativ bei linearer Abnahme) | 0.9
## param: t | Zeit | 100
## param: Nt | Bestand N(t) zur Zeit t | x
## beispiel: linwachstum(30,0.9,100,x)
## hinweis: Lineare Abnahme N(t)=N0−k·t: k mit Minus eingeben, z. B. linwachstum(50,-3,x,0)
Define LibPub linwachstum(zzn0,zzk,zzt,zznt)=Func
©linwachstum(N0,k,t,Nt): N(t)=N0+k·t – gesuchte Größe als x eingeben
Local zzmo,zzu,zza,zzb,zzc,zzd
zzmo:=setMode(5,2)
zzu:=0
If string(zzn0)="x" Then
zzu:=zzu+1
EndIf
If string(zzk)="x" Then
zzu:=zzu+1
EndIf
If string(zzt)="x" Then
zzu:=zzu+1
EndIf
If string(zznt)="x" Then
zzu:=zzu+1
EndIf
If zzu/=1 Then
Return "Fehler: genau eine Größe muss x sein (x darf keinen Wert haben)"
EndIf
zza:=zzn0
zzb:=zzk
zzc:=zzt
zzd:=zznt
If string(zznt)="x" Then
zzd:=zzn0+zzk*zzt
ElseIf string(zzn0)="x" Then
zza:=zznt-zzk*zzt
ElseIf string(zzk)="x" Then
If zzt=0 Then
Return "Fehler: t darf nicht 0 sein (k ist dann nicht bestimmt)"
EndIf
zzb:=(zznt-zzn0)/zzt
Else
If zzk=0 Then
Return "Fehler: k darf nicht 0 sein (der Bestand ändert sich dann nicht)"
EndIf
zzc:=(zznt-zzn0)/zzk
EndIf
Return ["N0",zza;"k",zzb;"t",zzc;"N(t)",zzd]
EndFunc
