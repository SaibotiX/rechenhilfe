## name: linearfaktoren
## gruppe: 5
## syntax: linearfaktoren(t,v)
## kurz: Zerlegt ein Polynom in Linearfaktoren (bei Bedarf komplex)
## param: t | Polynom, z. B. x^2-x-6 | x^2-x-6
## param: v | Variable des Polynoms | x
## beispiel: linearfaktoren(x^2-x-6,x)
## hinweis: x²+p·x+q = (x-x1)·(x-x2). Ohne reelle Nullstellen enthalten die Faktoren komplexe Zahlen.
Define LibPub linearfaktoren(zzt,zzv)=Func
©linearfaktoren(t,v): Polynom t in Linearfaktoren (v = Variable)
Local zzmo,zzq
zzq:=approx(zzv)
If getType(zzq)="NUM" Then
Return "Fehler: v muss eine Variable ohne gespeicherten Wert sein, z. B. x"
EndIf
zzmo:=setMode(4,2)
Return cFactor(zzt,zzv)
EndFunc
