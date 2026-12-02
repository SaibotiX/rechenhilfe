## name: erloes
## gruppe: 23
## syntax: erloes(p,x)
## kurz: Erlösfunktion E(x)=p·x bzw. pN(x)·x und Grenzerlös E'(x)
## param: p | Preis: Zahl (fester Preis) oder Preisfunktion pN(x), z. B. 120-6*x | 120-6*x
## param: x | Mengenvariable | x
## beispiel: erloes(120-6*x,x)
Define LibPub erloes(zzp,zzv)=Func
©erloes(p,x): Erlös E(x)=p·x bzw. pN(x)·x und Grenzerlös E'(x)
Local zzmo,zzq,zze
zzmo:=setMode(2,1)
zzmo:=setMode(5,1)
zzmo:=setMode(4,1)
zzq:=approx(zzv)
If getType(zzq)="NUM" Then
Return "Fehler: als Variable z. B. x angeben (die Variable darf keinen gespeicherten Wert haben)"
EndIf
zze:=expand(zzp*zzv,zzv)
Return ["Erlös E(x)",zze;"Grenzerlös E'(x)",derivative(zze,zzv)]
EndFunc
