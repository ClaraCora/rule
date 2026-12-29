DOMAIN-SUFFIX,localhost,DIRECT
DOMAIN,cc-api-data.adobe.io,DIRECT
DOMAIN-SUFFIX,adobe.com,REJECT
DOMAIN-SUFFIX,adobe.net,REJECT
DOMAIN-SUFFIX,adobe.io,REJECT
DOMAIN-SUFFIX,adobestats.io,REJECT
DOMAIN-SUFFIX,adobelogin.com,REJECT
DOMAIN-KEYWORD,photoshop,REJECT
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/Services/AdobeActivation.list,REJECT,"update-interval=86400"
RULE-SET,LAN,DIRECT,no-resolve
DOMAIN-SUFFIX,122.gov.cn,DIRECT,extended-matching
DOMAIN-KEYWORD,emby,"🎞️ Emby"
DOMAIN-SUFFIX,checkout.com,"🌐 国外代理"
DOMAIN-SUFFIX,adyen.com,"🌐 国外代理"
DOMAIN-SUFFIX,skrill.com,"🌐 国外代理"
DOMAIN-SUFFIX,payoneer.com,"🌐 国外代理"
DOMAIN-SUFFIX,revolut.com,"🌐 国外代理"
DOMAIN-SUFFIX,monzo.com,"🌐 国外代理"
DOMAIN-SUFFIX,westernunion.com,"🌐 国外代理"
DOMAIN-SUFFIX,remitly.com,"🌐 国外代理"
DOMAIN-SUFFIX,worldremit.com,"🌐 国外代理"
DOMAIN-SUFFIX,interactivebrokers.com,"🌐 国外代理"
DOMAIN-SUFFIX,ibkr.com,"🌐 国外代理"
DOMAIN-SUFFIX,robinhood.com,"🌐 国外代理"
DOMAIN-SUFFIX,webull.com,"🌐 国外代理"
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/Media/Emby.list,"🎞️ Emby","update-interval=86400"
RULE-SET,DomesticSupplement,DIRECT,extended-matching
DOMAIN-SUFFIX,aiplatform.googleapis.com,"🤖 AI服务"
DOMAIN,aiplatform.mtls.googleapis.com,"🤖 AI服务"
DOMAIN-WILDCARD,*-aiplatform.googleapis.com,"🤖 AI服务"
DOMAIN-WILDCARD,*-aiplatform.mtls.googleapis.com,"🤖 AI服务"
DOMAIN-WILDCARD,aiplatform.*.rep.googleapis.com,"🤖 AI服务"
DOMAIN-WILDCARD,aiplatform.*.rep.mtls.googleapis.com,"🤖 AI服务"
DOMAIN-WILDCARD,content-aiplatform.*.rep.googleapis.com,"🤖 AI服务"
DOMAIN-WILDCARD,content-aiplatform.*.rep.mtls.googleapis.com,"🤖 AI服务"
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/AI/DomesticAI.list,DIRECT,"update-interval=86400"
DOMAIN-SUFFIX,muse.ai,"🤖 AI服务",extended-matching
DOMAIN-SUFFIX,metaaivm.com,"🤖 AI服务",extended-matching
DOMAIN-SUFFIX,meta.ai,"🤖 AI服务",extended-matching
DOMAIN,www.meta.com,"🤖 AI服务",extended-matching
DOMAIN-SUFFIX,auth.meta.com,"🤖 AI服务",extended-matching
DOMAIN-SUFFIX,accounts.meta.com,"🤖 AI服务",extended-matching
DOMAIN-SUFFIX,accountscenter.meta.com,"🤖 AI服务",extended-matching
DOMAIN-SUFFIX,login.meta.com,"🤖 AI服务",extended-matching
DOMAIN-SUFFIX,facebook.com,"🤖 AI服务",extended-matching
DOMAIN-SUFFIX,facebook.net,"🤖 AI服务",extended-matching
DOMAIN-SUFFIX,fbcdn.net,"🤖 AI服务",extended-matching
DOMAIN-SUFFIX,fbcdn.com,"🤖 AI服务",extended-matching
DOMAIN,fbcdn-a.akamaihd.net,"🤖 AI服务",extended-matching
DOMAIN-SUFFIX,fbsbx.com,"🤖 AI服务",extended-matching
DOMAIN-SUFFIX,fbsbx.net,"🤖 AI服务",extended-matching
DOMAIN-SUFFIX,fb.com,"🤖 AI服务",extended-matching
DOMAIN-SUFFIX,fb.me,"🤖 AI服务",extended-matching
DOMAIN-SUFFIX,fb.watch,"🤖 AI服务",extended-matching
DOMAIN-SUFFIX,fb.gg,"🤖 AI服务",extended-matching
DOMAIN-SUFFIX,fbwat.ch,"🤖 AI服务",extended-matching
DOMAIN-SUFFIX,fburl.com,"🤖 AI服务",extended-matching
DOMAIN-SUFFIX,accountkit.com,"🤖 AI服务",extended-matching
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/AI/ForeignAI.list,"🤖 AI服务","update-interval=86400"
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/Services/Speedtest.list,"⚡ 测速服务","update-interval=86400",no-resolve
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/Social/Telegram.list,"✈️ Telegram","update-interval=86400",no-resolve
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/Social/Instagram.list,"📷 Instagram","update-interval=86400"
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/Social/Twitter.list,"🐦 Twitter","update-interval=86400",no-resolve
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/Social/Facebook.list,"💬 国外社交","update-interval=86400",no-resolve
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/Social/Discord.list,"💬 国外社交","update-interval=86400"
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/Social/Reddit.list,"💬 国外社交","update-interval=86400"
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/Social/LinkedIn.list,"💬 国外社交","update-interval=86400"
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/Social/Threads.list,"💬 国外社交","update-interval=86400"
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/Social/Snap.list,"💬 国外社交","update-interval=86400"
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/Social/Pinterest.list,"💬 国外社交","update-interval=86400"
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/Social/Signal.list,"💬 国外社交","update-interval=86400"
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/Social/Whatsapp.list,"💬 国外社交","update-interval=86400",no-resolve
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/Social/TikTok.list,"🎵 TikTok","update-interval=86400"
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/Finance/PayPal.list,"🌐 国外代理","update-interval=86400"
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/Finance/CryptoCombined.list,"🌐 国外代理","update-interval=86400"
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/Finance/Stripe.list,"🌐 国外代理","update-interval=86400"
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/Finance/Wise.list,"🌐 国外代理","update-interval=86400"
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/Finance/N26.list,"🌐 国外代理","update-interval=86400"
RULE-SET,FitnessPlus,"🌐 国外代理"
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/Apple/TestFlight.list,"🧪 TestFlight","update-interval=86400"
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/Apple/AppleCDN.list,DIRECT,"update-interval=86400"
DOMAIN-SUFFIX,crashlytics.com,"🔍 谷歌服务"
DOMAIN-SUFFIX,live.com.akadns.net,"🪟 Microsoft"
DOMAIN-SUFFIX,microsoft.com.akadns.net,"🪟 Microsoft"
DOMAIN-SUFFIX,oaspapps.com.akadns.net,"🪟 Microsoft"
DOMAIN-SUFFIX,onecollector.cloudapp.aria.akadns.net,"🪟 Microsoft"
DOMAIN-SUFFIX,skype-edf.akadns.net,"🪟 Microsoft"
DOMAIN-SUFFIX,skypedata.akadns.net,"🪟 Microsoft"
DOMAIN-SUFFIX,windows.com.akadns.net,"🪟 Microsoft"
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/Apple/Apple.list,"🍎 Apple","update-interval=86400",no-resolve
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/Media/YouTube.list,"📺 YouTube","update-interval=86400",no-resolve
DOMAIN-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/Media/Netflix_domain-set.list,"🍿 Netflix","update-interval=86400"
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/Media/Netflix_rule-set.list,"🍿 Netflix","update-interval=86400",no-resolve
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/Media/Disney.list,"🎬 Disney","update-interval=86400"
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/Media/Spotify.list,"🎵 音乐流媒体","update-interval=86400",no-resolve
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/Media/HBO.list,"📡 其他流媒体","update-interval=86400"
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/Services/GitHub.list,"🐙 GitHub","update-interval=86400"
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/Services/Microsoft.list,"🪟 Microsoft","update-interval=86400"
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/China/WeChat.list,DIRECT,"update-interval=86400",no-resolve
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/China/DouYin.list,DIRECT,"update-interval=86400"
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/China/BiliBili.list,DIRECT,"update-interval=86400",no-resolve
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/China/XiaoMi.list,DIRECT,"update-interval=86400",no-resolve
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/China/KugouKuwo.list,DIRECT,"update-interval=86400",no-resolve
DOMAIN-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/China/Tencent_domain-set.list,DIRECT,"update-interval=86400"
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/China/Tencent_rule-set.list,DIRECT,"update-interval=86400",no-resolve
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/China/JingDong.list,DIRECT,"update-interval=86400"
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/China/NetEase.list,DIRECT,"update-interval=86400",no-resolve
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/China/Baidu.list,DIRECT,"update-interval=86400"
DOMAIN-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/China/Alibaba_domain-set.list,DIRECT,"update-interval=86400"
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/China/Alibaba_rule-set.list,DIRECT,"update-interval=86400",no-resolve
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/China/Pinduoduo.list,DIRECT,"update-interval=86400"
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/China/ChinaMobile.list,DIRECT,"update-interval=86400",no-resolve
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/China/ChinaTelecom.list,DIRECT,"update-interval=86400"
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/China/ChinaUnicom.list,DIRECT,"update-interval=86400",no-resolve
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/Games/ChinaGame.list,DIRECT,"update-interval=86400"
DOMAIN,o33249.ingest.us.sentry.io,"🌐 国外代理"
DOMAIN-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/Media/GlobalMedia_domain-set.list,"📡 其他流媒体","update-interval=86400"
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/Media/GlobalMedia_rule-set.list,"📡 其他流媒体","update-interval=86400",no-resolve
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/Games/GlobalGame.list,"🌐 国外代理","update-interval=86400"
DOMAIN-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/Services/Google_domain-set.list,"🔍 谷歌服务","update-interval=86400"
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/Services/Google_rule-set.list,"🔍 谷歌服务","update-interval=86400",no-resolve
DOMAIN-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/Services/Cloudflare_domain-set.list,"🌐 国外代理","update-interval=86400"
DOMAIN-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/China/China_domain-set.list,DIRECT,"update-interval=86400"
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/China/China_rule-set.list,DIRECT,"update-interval=86400",no-resolve
DOMAIN-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/Services/Global_domain-set.list,"🌐 国外代理","update-interval=86400"
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/Services/Global_rule-set.list,"🌐 国外代理","update-interval=86400",no-resolve
RULE-SET,https://raw.githubusercontent.com/ClaraCora/rule/main/custom/Surge/China/ChinaASN.list,DIRECT,"update-interval=86400",no-resolve
DOMAIN-SUFFIX,cn,DIRECT,extended-matching
GEOIP,CN,DIRECT
FINAL,🦄 漏网之鱼,dns-failed
