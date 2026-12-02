## name: stammfunktion
## gruppe: 16
## syntax: stammfunktion(f,x)
## kurz: Eine Stammfunktion F von f (ohne +C, Bogenmaß)
## param: f | Funktionsterm, z. B. 2*sin(3*x)+exp(-x) | 2*sin(3*x)+exp(-x)
## param: x | Integrationsvariable | x
## beispiel: stammfunktion(2*sin(3*x)+exp(-x),x)
## hinweis: Alle Stammfunktionen: F(x)+C. Deine Lösung kann sich um eine Konstante unterscheiden – prüfe mit iststammfkt.
Define LibPub stammfunktion(zzf,zzv)=Func
©stammfunktion(f,x): Stammfunktion F von f (ohne +C, Bogenmaß)
Local zzmo,zzq
zzmo:=setMode(2,1)
zzq:=approx(zzv)
If getType(zzq)="NUM" Then
Return "Fehler: als Variable z. B. x angeben (die Variable darf keinen gespeicherten Wert haben)"
EndIf
Return integral(zzf,zzv)
EndFunc
