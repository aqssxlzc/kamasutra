#!/usr/bin/env python3
"""Devanagari -> IAST transliteration (sūtra-level, for cross-reference only)."""
import sys, unicodedata
V={'अ':'a','आ':'ā','इ':'i','ई':'ī','उ':'u','ऊ':'ū','ऋ':'ṛ','ॠ':'ṝ','ऌ':'ḷ','ए':'e','ऐ':'ai','ओ':'o','औ':'au'}
M={'ा':'ā','ि':'i','ी':'ī','ु':'u','ू':'ū','ृ':'ṛ','ॄ':'ṝ','ॢ':'ḷ','े':'e','ै':'ai','ो':'o','ौ':'au'}
C={'क':'k','ख':'kh','ग':'g','घ':'gh','ङ':'ṅ','च':'c','छ':'ch','ज':'j','झ':'jh','ञ':'ñ','ट':'ṭ','ठ':'ṭh','ड':'ḍ','ढ':'ḍh','ण':'ṇ','त':'t','थ':'th','द':'d','ध':'dh','न':'n','प':'p','फ':'ph','ब':'b','भ':'bh','म':'m','य':'y','र':'r','ल':'l','व':'v','श':'ś','ष':'ṣ','स':'s','ह':'h'}
VL={'क़':'q','ख़':'kh','ग़':'ġ','ज़':'z','ड़':'ṛ','ढ़':'ṛh','फ़':'f','ळ':'ḷ'}
def tr(s):
    out=[];i=0
    while i<len(s):
        ch=s[i]
        if ch in C or ch in VL:
            out.append((C|VL)[ch])
            if i+1<len(s) and s[i+1] in M: out.append(M[s[i+1]]); i+=2
            elif i+1<len(s) and s[i+1]=='्': i+=2
            elif i+1<len(s) and s[i+1] in (' ','\n','.','।'): out.append('a'); i+=1
            else: out.append('a'); i+=1
            continue
        if ch in V: out.append(V[ch])
        elif ch in M: out.append(M[ch])
        elif ch=='ं': out.append('ṃ')
        elif ch=='ँ': out.append('m̐')
        elif ch=='ः': out.append('ḥ')
        elif ch=='ऽ': out.append("'")
        elif ch=='।': out.append('|')
        elif ch=='॥': out.append('||')
        else: out.append(ch)
        i+=1
    return ''.join(out)
if __name__=='__main__':
    print(tr(open(sys.argv[1],encoding='utf-8').read() if len(sys.argv)>1 else sys.stdin.read()))
