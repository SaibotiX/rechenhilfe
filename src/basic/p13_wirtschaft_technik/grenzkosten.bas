## name: grenzkosten
## gruppe: 23
## syntax: grenzkosten(K,x)
## kurz: Grenzkostenfunktion K'(x) (1. Ableitung der Kostenfunktion)
## param: K | Kostenfunktion K(x), z. B. x^3-12*x^2+60*x+98 | x^3-12*x^2+60*x+98
## param: x | Mengenvariable | x
## beispiel: grenzkosten(x^3-12*x^2+60*x+98,x)
## hinweis: Wert an einer Stelle: gk:=grenzkosten(K,x) speichern, dann gk|x=5 eingeben (|x=5 nicht an den Aufruf hängen).
Define LibPub grenzkosten(zzk,zzv)=Func
©grenzkosten(K,x): Grenzkostenfunktion K'(x)
Local zzmo,zzq
zzmo:=setMode(2,1)
zzmo:=setMode(5,1)
zzmo:=setMode(4,1)
zzq:=approx(zzv)
If getType(zzq)="NUM" Then
Return "Fehler: als Variable z. B. x angeben (die Variable darf keinen gespeicherten Wert haben)"
EndIf
Return derivative(zzk,zzv)
EndFunc
