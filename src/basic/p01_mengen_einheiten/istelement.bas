## name: istelement
## gruppe: 1
## syntax: istelement(e,M)
## kurz: Prüft, ob e ein Element der Menge M ist (true oder false)
## param: e | gesuchtes Element (Zahl oder Symbol) | 3
## param: M | Menge als Liste in geschweiften Klammern | {1,2,3,4,5}
## beispiel: istelement(3,{1,2,3,4,5})
## hinweis: true = e ist Element von M, false = e ist nicht Element von M
Define LibPub istelement(zze,zzm)=Func
©istelement(e,M): true, wenn e Element der Menge M (Liste) ist
Local zzi,zzq,zzen
If left(string(zzm),1)/="{" Then
Return "Fehler: M als Liste eingeben, z. B. {1,2,3}"
EndIf
zzen:=0
If getType(zze)="NUM" Then
zzen:=1
EndIf
For zzi,1,dim(zzm)
zzq:=zzm[zzi]
If zzen=1 and getType(zzq)="NUM" Then
If zze=zzq Then
Return true
EndIf
ElseIf string(zze)=string(zzq) Then
Return true
EndIf
EndFor
Return false
EndFunc
