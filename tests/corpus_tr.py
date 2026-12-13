"""Evaluation corpus: correctly written Turkish sentences.

The ASCII input for each sentence is made by stripping its Turkish letters
(get_language("tr").asciify), which is exactly what typing on an English layout produces.
The sentences were written for this corpus, not picked from the deasciifier's
training data or tuned to its output.
"""

SENTENCES = [
    "Çocuklar bahçede güneşin altında oynuyordu.",
    "Bu sabah saçımı kısa kestirdim.",
    "Kapı açık kalmış, içeri soğuk hava giriyor.",
    "Odanın ışığı çok loştu, kitabı okuyamadım.",
    "İstanbul'dan İzmir'e otobüsle altı saatte gittik.",
    "Yarın öğleden sonra toplantıya katılamayacağım.",
    "Öğretmenimiz sınav sonuçlarını haftaya açıklayacak.",
    "Şu çiçekleri pencerenin önüne koyar mısın?",
    "Kışın dağ köylerinde yollar sık sık kapanır.",
    "Çay demlenirken ekmekleri kızarttım.",
    "Güzel bir gün geçirdik, akşam da sahilde yürüdük.",
    "Şirketin yeni müdürü çalışanlarla tek tek görüştü.",
    "Bu konuyu daha önce hiç düşünmemiştim.",
    "Küçük kardeşim üniversite sınavına hazırlanıyor.",
    "Doktor ilaçları düzenli içmemi söyledi.",
    "Ağaçların yaprakları sonbaharda sararıp düşüyor.",
    "Müziğin sesini biraz kısar mısın, başım ağrıyor.",
    "Hafta sonu arkadaşlarla pikniğe gideceğiz.",
    "Bilgisayarım çok yavaşladı, belki de virüs vardır.",
    "Gölün kıyısında küçük bir ahşap ev vardı.",
    "Annem bugün fırında patatesli börek yaptı.",
    "Uçağımız rötar yaptığı için havalimanında beklemek zorunda kaldık.",
    "Saçma sapan şeylerle vakit kaybetmeyelim.",
    "Işıkları söndürmeyi unutma, elektrik faturası çok geliyor.",
    "Türkçe karakterleri doğru yazmak önemlidir.",
    "Kuşlar sabahın erken saatlerinde ötmeye başladı.",
    "Şoför otobüsü durağın önünde durdurdu.",
    "Dün gece yağmur yağdı, sokaklar ıslaktı.",
    "Bu işi bitirmeden eve gitmeyeceğim.",
    "Çok teşekkür ederim, yardımınız için minnettarım.",
    "Sınıftaki öğrencilerin çoğu ödevini zamanında teslim etti.",
    "Gözlüğümü nereye koyduğumu hatırlamıyorum.",
    "Şehir merkezinde yeni bir alışveriş merkezi açıldı.",
    "Ölçüleri yanlış aldığımız için dolap sığmadı.",
    "Çarşamba günü saat üçte buluşalım mı?",
    "Bahar gelince bütün ağaçlar çiçek açtı.",
    "Kırmızı ışıkta durmayan sürücüye ceza kesildi.",
    "Soğuk havada sıcak bir çorba içmek iyi gelir.",
    "İŞ BAŞVURUSU İÇİN SON GÜN CUMA.",
    "ANKARA İLE İSTANBUL ARASINDA HIZLI TREN ÇALIŞIYOR.",
    "İzmir'in havası bugün çok güzel.",
    "Mesajını gördüm ama cevap yazmaya vaktim olmadı.",
]
