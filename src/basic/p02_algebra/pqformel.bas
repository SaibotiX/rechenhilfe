## name: pqformel
## gruppe: 5
## syntax: pqformel(p,q)
## kurz: Löst x²+p·x+q=0 (kleine Lösungsformel)
## param: p | Koeffizient von x | -5
## param: q | Konstante | 6
## beispiel: pqformel(-5,6)
## hinweis: Bei negativer Diskriminante gibt es keine reelle Lösung; x1 und x2 sind dann komplexe Zahlen.
Define LibPub pqformel(zzp,zzq)=Func
©pqformel(p,q): löst x²+p·x+q=0, Diskriminante (p/2)²-q
Local zzmo,zztp,zztq,zzd,zzw,zzn
zztp:=approx(zzp)
zztq:=approx(zzq)
If getType(zztp)/="NUM" or getType(zztq)/="NUM" Then
Return "Fehler: p und q müssen reelle Zahlen sein"
EndIf
zzmo:=setMode(4,2)
zzd:=(zzp/2)^2-zzq
zzw:=sqrt(zzd)
If zzd>0 Then
zzn:=2
ElseIf zzd=0 Then
zzn:=1
Else
zzn:=0
EndIf
Return ["Diskriminante",zzd;"Reelle Lösungen",zzn;"x1",0-zzp/2-zzw;"x2",0-zzp/2+zzw]
EndFunc
