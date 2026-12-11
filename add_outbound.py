"""Add contextual outbound links to authoritative sources on SUPPORTING pages only (never money pages)."""
import re, sys
GC="https://www.gamblingcommission.gov.uk/"
RTS="https://www.gamblingcommission.gov.uk/licensees-and-businesses/guide/remote-gambling-and-software-technical-standards"
MGA="https://www.mga.org.mt/"; AGCO="https://www.agco.ca/"; IGO="https://igamingontario.ca/"
WK="https://en.wikipedia.org/wiki/"
KYC=WK+"Know_your_customer"; RNG=WK+"Random_number_generator"; RTP=WK+"Return_to_player"; OG=WK+"Online_gambling"
PLAN={
 "igaming-regulations-uk":[("UKGC",GC),("RTS",RTS),("ISO/IEC 27001","https://www.iso.org/standard/27001")],
 "igaming-regulations-malta":[("Malta Gaming Authority",MGA)],
 "igaming-regulations-ontario":[("AGCO",AGCO),("iGaming Ontario",IGO)],
 "igaming-licensing":[("MGA",MGA),("UKGC",GC),("AGCO",AGCO),("RTP",RTP)],
 "igaming-regulations":[("KYC",KYC),("RNG",RNG)],
 "igaming-kyc":[("KYC",KYC),("sanctions","https://ofac.treasury.gov/sanctions-programs-and-country-information"),("UKGC",GC)],
 "igaming-infrastructure":[("DDoS","https://www.cloudflare.com/learning/ddos/what-is-a-ddos-attack/")],
 "igaming-payment-gateway-integration":[("PCI-DSS","https://www.pcisecuritystandards.org/")],
 "where-is-igaming-legal":[("UKGC",GC),("MGA",MGA)],
 "igaming-industry-growth":[("Grand View Research","https://www.grandviewresearch.com/industry-analysis/online-gambling-market"),("online gambling",OG)],
 "igaming-industry":[("online gambling",OG)],
 "blog/igaming-market-size-forecast-2026":[("online gambling",OG),("lottery","https://www.lotteries.org/")],
 "blog/state-of-igaming-industry-2026":[("online gambling",OG),("KYC",KYC)],
 "blog/igaming-industry-trends-2026":[("online gambling",OG)],
 "how-to-choose-igaming-development-company":[("RNG",RNG),("KYC",KYC)],
 "best-igaming-software-development-companies":[("KYC",KYC)],
 "igaming-software-providers-compared":[("RNG",RNG)],
 "responsible-gaming":[("GamCare","https://www.gamcare.org.uk/"),("BeGambleAware","https://www.begambleaware.org/"),("Gamblers Anonymous","https://www.gamblersanonymous.org/")],
}
total=0
for page,items in PLAN.items():
    f=f"{page}/index.html"; s=open(f,encoding="utf-8").read(); n=0
    if 'rel="noopener"' in s and 'data-out' in s: continue
    mi=s.index("<main"); me=s.index("</main>")
    head,main,tail=s[:mi],s[mi:me],s[me:]
    for phrase,url in items:
        if url in main: continue
        done=False
        for m in re.finditer(r"<p>(.*?)</p>",main,re.S):
            inner=m.group(1)
            # split on tags, only touch text nodes not inside <a>
            parts=re.split(r"(<[^>]+>)",inner); depth=0; out=[]; hit=False
            for seg in parts:
                if seg.startswith("<"):
                    if re.match(r"<a[ >]",seg): depth+=1
                    elif seg.startswith("</a"): depth-=1
                    out.append(seg)
                elif not hit and depth==0 and phrase in seg:
                    out.append(seg.replace(phrase,f'<a href="{url}" target="_blank" rel="noopener" data-out>{phrase}</a>',1)); hit=True
                else: out.append(seg)
            if hit:
                main=main[:m.start(1)]+"".join(out)+main[m.end(1):]; done=True; n+=1; break
        print(("  +" if done else "  MISS"),page,phrase)
    open(f,"w",encoding="utf-8",newline="").write(head+main+tail); total+=n
print("links added:",total)
