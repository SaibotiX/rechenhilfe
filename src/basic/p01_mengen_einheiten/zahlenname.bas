## name: zahlenname
## gruppe: 25
## syntax: zahlenname(p)
## kurz: Name der Zehnerpotenz 10^p in der langen und der kurzen Skala
## param: p | Exponent von 10: Vielfaches von 3 von 0 bis 99 | 9
## beispiel: zahlenname(9)
## hinweis: Lange Skala = deutsch (Milliarde), kurze Skala = englisch/USA (Billion). 10^p = Million^(p/6) = Tausend^(p/3)
Define LibPub zahlenname(zzp)=Func
©zahlenname(p): Name von 10^p (p = 0, 3, 6 ... 99), lange und kurze Skala
Local zzl,zzk,zzi,zzml
If getType(zzp)/="NUM" Then
Return "Fehler: p muss ein Vielfaches von 3 von 0 bis 99 sein"
EndIf
If zzp<0 or zzp>99 Then
Return "Fehler: p muss ein Vielfaches von 3 von 0 bis 99 sein"
EndIf
If mod(zzp,3)/=0 Then
Return "Fehler: p muss ein Vielfaches von 3 von 0 bis 99 sein"
EndIf
zzi:=exact(zzp/3)+1
zzl:={"Eins","Tausend","Million","Milliarde","Billion","Billiarde","Trillion","Trilliarde","Quadrillion","Quadrilliarde","Quintillion","Quintilliarde"}
zzl:=augment(zzl,{"Sextillion","Sextilliarde","Septillion","Septilliarde","Oktillion","Oktilliarde","Nonillion","Nonilliarde","Dezillion","Dezilliarde","Undezillion","Undezilliarde"})
zzl:=augment(zzl,{"Dodezillion","Dodezilliarde","Tredezillion","Tredezilliarde","Quattuordezillion","Quattuordezilliarde","Quindezillion","Quindezilliarde","Sexdezillion","Sexdezilliarde"})
zzk:={"Eins","Tausend","Million","Billion","Trillion","Quadrillion","Quintillion","Sextillion","Septillion","Oktillion","Nonillion","Dezillion"}
zzk:=augment(zzk,{"Undezillion","Dodezillion","Tredezillion","Quattuordezillion","Quindezillion","Sexdezillion","Septendezillion","Oktodezillion","Novemdezillion","Vigintillion"})
zzk:=augment(zzk,{"Unvigintillion","Dovigintillion","Trevigintillion","Quattuorvigintillion","Quinvigintillion","Sexvigintillion","Septenvigintillion","Oktovigintillion","Novemvigintillion"})
zzk:=augment(zzk,{"Trigintillion","Untrigintillion","Dotrigintillion"})
If mod(zzp,6)=0 Then
zzml:=exact(zzp/6)
Else
zzml:=approx(zzp/6)
EndIf
Return ["Exponent p",exact(zzp);"Lange Skala",zzl[zzi];"Million hoch",zzml;"Kurze Skala",zzk[zzi];"Tausend hoch",zzi-1]
EndFunc
