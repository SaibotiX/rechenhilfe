## name: massstab
## gruppe: 25
## syntax: massstab(pl,m,wi)
## kurz: Maßstab 1 : m: Plan, Maßstabszahl, Wirklichkeit (Gesuchtes = x)
## param: pl | Länge im Plan | 3
## param: m | Maßstabszahl m (Maßstab 1 : m) | 4
## param: wi | Länge in Wirklichkeit (gleiche Einheit wie im Plan) | x
## beispiel: massstab(3,4,x)
## hinweis: Plan und Wirklichkeit in derselben Einheit; danach z. B. mit umrechnen von cm in km umwandeln
Define LibPub massstab(zzpl,zzm,zzwi)=Func
©massstab(pl,m,wi): Maßstab 1 : m, Wirklichkeit = Plan·m; gesucht = x
Local zzu,zzk,zzl,zzv
zzu:=0
zzk:=1
If string(zzpl)="x" Then
zzu:=zzu+1
zzk:=1
EndIf
If string(zzm)="x" Then
zzu:=zzu+1
zzk:=2
EndIf
If string(zzwi)="x" Then
zzu:=zzu+1
zzk:=3
EndIf
If zzu/=1 Then
Return "Fehler: genau eine Größe muss x sein (x darf keinen Wert haben)"
EndIf
If zzk=1 Then
If zzm<=0 or zzwi<=0 Then
Return "Fehler: Längen und Maßstabszahl müssen größer als 0 sein"
EndIf
zzv:=zzwi/zzm
ElseIf zzk=2 Then
If zzpl<=0 or zzwi<=0 Then
Return "Fehler: Längen und Maßstabszahl müssen größer als 0 sein"
EndIf
zzv:=zzwi/zzpl
Else
If zzpl<=0 or zzm<=0 Then
Return "Fehler: Längen und Maßstabszahl müssen größer als 0 sein"
EndIf
zzv:=zzpl*zzm
EndIf
If getType(zzv)="NUM" Then
If fPart(zzv)/=0 Then
zzv:=approx(zzv)
EndIf
EndIf
zzl:={zzpl,zzm,zzwi}
zzl[zzk]:=zzv
Return ["Länge im Plan",zzl[1];"Maßstabszahl m",zzl[2];"Wirklichkeit",zzl[3]]
EndFunc
