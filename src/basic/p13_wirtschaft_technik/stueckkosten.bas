## name: stueckkosten
## gruppe: 23
## syntax: stueckkosten(K,x)
## kurz: Stückkostenfunktion (Durchschnittskosten) K(x)/x
## param: K | Kostenfunktion K(x), z. B. x^3-12*x^2+60*x+98 | x^3-12*x^2+60*x+98
## param: x | Mengenvariable | x
## beispiel: stueckkosten(x^3-12*x^2+60*x+98,x)
## hinweis: Ergebnis in Teilbrüchen, z. B. x²-12·x+60+98/x. Wert an einer Stelle: sk:=stueckkosten(K,x), dann sk|x=5.
Define LibPub stueckkosten(zzk,zzv)=Func
©stueckkosten(K,x): Stückkosten (Durchschnittskosten) K(x)/x
Local zzmo,zzq
zzmo:=setMode(2,1)
zzmo:=setMode(5,1)
zzmo:=setMode(4,1)
zzq:=approx(zzv)
If getType(zzq)="NUM" Then
Return "Fehler: als Variable z. B. x angeben (die Variable darf keinen gespeicherten Wert haben)"
EndIf
Return expand(zzk/zzv,zzv)
EndFunc
