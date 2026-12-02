## name: gewinn
## gruppe: 23
## syntax: gewinn(K,p,x)
## kurz: Gewinnfunktion G(x)=E(x)-K(x) mit E(x)=p·x bzw. pN(x)·x
## param: K | Kostenfunktion K(x), z. B. x^3-12*x^2+60*x+98 | x^3-12*x^2+60*x+98
## param: p | Preis: Zahl (fester Preis) oder Preisfunktion pN(x), z. B. 120-6*x | 120-6*x
## param: x | Mengenvariable | x
## beispiel: gewinn(x^3-12*x^2+60*x+98,120-6*x,x)
## hinweis: Wert an einer Stelle: gw:=gewinn(K,p,x), dann gw|x=5. Gewinngrenzen, Maximum, Cournot: gewinnanalyse.
Define LibPub gewinn(zzk,zzp,zzv)=Func
©gewinn(K,p,x): Gewinnfunktion G(x)=p·x-K(x) (p Zahl oder pN(x))
Local zzmo,zzq
zzmo:=setMode(2,1)
zzmo:=setMode(5,1)
zzmo:=setMode(4,1)
zzq:=approx(zzv)
If getType(zzq)="NUM" Then
Return "Fehler: als Variable z. B. x angeben (die Variable darf keinen gespeicherten Wert haben)"
EndIf
Return expand(zzp*zzv-zzk,zzv)
EndFunc
