## name: kwurzeln
## gruppe: 9
## syntax: kwurzeln(z,n)
## kurz: Alle n komplexen n-ten Wurzeln von z als Liste
## param: z | komplexe Zahl a+b·i (i als @i oder aus der π-Palette) | -8
## param: n | Wurzelexponent (1, 2, 3, ...) | 3
## beispiel: kwurzeln(-8,3)
## hinweis: Reihenfolge k = 0, 1, ..., n-1; exakt, wenn der Winkel der Wurzel ein Vielfaches von 30° oder 45° ist, sonst dezimal
Define LibPub kwurzeln(zzz,zzn)=Func
©kwurzeln(z,n): Liste aller n komplexen n-ten Wurzeln von z
Local zzmo,zzi,zzr,zzb,zzg,zzk,zzl,zzj,zzt,zzq
zzmo:=setMode(2,2)
zzmo:=setMode(4,2)
zzb:=approx(abs(zzz))
If getType(zzb)/="NUM" Then
Return "Fehler: z muss eine Zahl sein (i als @i oder aus der π-Palette)"
EndIf
zzq:=approx(zzn)
If getType(zzq)/="NUM" Then
Return "Fehler: n muss eine natürliche Zahl sein (1, 2, 3, ...)"
EndIf
If zzq<1 or fPart(zzq)/=0 Then
Return "Fehler: n muss eine natürliche Zahl sein (1, 2, 3, ...)"
EndIf
If zzq=1 Then
Return {zzz}
EndIf
zzl:=newList(zzn)
If zzb=0 Then
Return zzl
EndIf
zzi:=sqrt(0-1)
zzg:=approx(angle(zzz))
zzk:=round(zzg/15,0)
If abs(zzg-15*zzk)<10^(0-9) Then
zzg:=15*exact(zzk)
EndIf
zzr:=abs(zzz)^(1/zzn)
For zzj,1,zzn
zzt:=(zzg+360*(zzj-1))/zzn
zzq:=approx(zzt)
If mod(zzq,30)=0 or mod(zzq,45)=0 Then
zzl[zzj]:=zzr*(cos(zzt)+zzi*sin(zzt))
Else
zzl[zzj]:=approx(zzr*(cos(zzt)+zzi*sin(zzt)))
EndIf
EndFor
Return zzl
EndFunc
