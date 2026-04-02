import os
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
model = genai.GenerativeModel('gemini-2.5-pro')


class ProjectAnalyzer:
    def __init__(self, project_path):
        self.project_path = project_path

        self.ignore_list = {
            'node_modules', 'dist', 'build', 'bin', 'obj',
            'vendor', 'target', 'out', '.git', '.vs', '.idea',
            '__pycache__', 'migrations', 'coverage', 'logs'
        }
        self.ignore_keywords = {'env', 'venv', 'cache', 'tmp', '.next', '.nuxt'}

        self.valid_extensions = {
            '.py', '.js', '.ts', '.jsx', '.tsx', '.cs', '.cpp', '.c', '.h',
            '.java', '.go', '.rs', '.rb', '.php',
            '.html', '.css', '.scss', '.sql',
            '.json', '.yaml', '.yml', '.toml',
            '.md', '.txt', '.env.example'
        }
        self.skip_filenames = {'package-lock.json', 'yarn.lock', 'pnpm-lock.yaml', 'poetry.lock'}
        self.max_files = 300
        self.max_file_size = 100 * 1024  # 100 KB

    def get_all_code(self):
        full_context = ""
        file_count = 0
        file_tree = []

        for root, dirs, files in os.walk(self.project_path):
            # Akıllı filtreleme
            dirs[:] = sorted([
                d for d in dirs
                if not d.startswith('.')
                and d not in self.ignore_list
                and not any(key in d.lower() for key in self.ignore_keywords)
            ])

            for file in sorted(files):
                if file_count >= self.max_files:
                    print(f"⚠️ Limit aşıldı! Sadece ilk {self.max_files} dosya alınıyor.")
                    return full_context, file_tree

                if file in self.skip_filenames:
                    continue

                ext = os.path.splitext(file)[1].lower()
                if ext not in self.valid_extensions:
                    continue

                file_path = os.path.join(root, file)

                if os.path.getsize(file_path) > self.max_file_size:
                    print(f"⏭️ Atlandı (çok büyük): {file}")
                    continue

                relative_path = os.path.relpath(file_path, self.project_path)
                file_tree.append(relative_path)

                try:
                    with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
                        content = f.read()
                        full_context += f"\n\n{'='*60}\n📄 FILE: {relative_path}\n{'='*60}\n{content}"
                        file_count += 1
                        print(f"📄 Okundu ({file_count}): {relative_path}")
                except Exception as e:
                    print(f"⚠️ Okunamadı: {relative_path} — {e}")
                    continue

        return full_context, file_tree

    def analyze_project(self):
        codebase, file_tree = self.get_all_code()

        if not codebase:
            return "Bu klasörde okunacak geçerli bir kod dosyası bulunamadı."

        file_tree_str = "\n".join(f"  {f}" for f in file_tree)

        prompt = f"""Sen deneyimli bir yazılım mühendisi ve teknik dokümantasyon uzmanısın.
Senden bir yazılım projesinin kaynak kodunu analiz edip, bir üniversite dersi için akademik düzeyde, **Türkçe** bir proje raporu yazmanı istiyorum.

---

## GÖREVİN

Aşağıdaki codebase'i dikkatlice oku ve YALNIZCA aşağıdaki şablonu eksiksiz doldur.
Şablondan sapma. Bölüm başlıklarını aynen koru. Her bölümü dolu ve detaylı yaz.

---

## 1. Projenin Genel Amacı ve Kapsamı

[Bu bölümde 2-3 paragraflık genel bakış yaz.]
- Projenin hangi problemi çözdüğünü ve neden gerekli olduğunu açıkla
- Hedef kullanıcı kitlesi kimdir?
- Projenin kapsamı nedir, ne yapıyor ve ne yapmıyor?

---

## 2. Sistem Mimarisi ve Bileşenler

[Projenin katmanlarını ve bileşenlerini anlat.]
- Ana bileşenleri ve katmanları listele (Frontend / Backend / Veritabanı / API vb.)
- Her bileşenin sorumluluğunu 1-2 cümleyle açıkla
- Bileşenler arası ilişkiyi metin tabanlı bir diyagram veya madde listesiyle göster

---

## 3. Kullanılan Teknolojiler ve Kütüphaneler

[Tüm teknoloji, framework ve kütüphaneleri tabloda listele.]

| Teknoloji / Kütüphane | Amaç | Kategori |
|---|---|---|
| ... | ... | ... |

---

## 4. Temel İş Mantığı ve Veri Akışı

[Projenin en kritik iş süreçlerini adım adım anlat.]
- Kullanıcı bir işlemi başlattığında sistemin içinden geçtiği adımları listele
- Veri nasıl üretiliyor, dönüştürülüyor ve iletiliyor?
- Varsa API çağrıları veya servis akışları açıkla

---

## 5. Dosya ve Modül Yapısı

[Projenin klasör/dosya organizasyonunu göster.]

Aşağıdaki dosya ağacını kullanarak her dosya/klasörün rolünü açıkla:

```
{file_tree_str}
```

Her önemli dosya veya klasör için yanına ne işe yaradığını yaz.

---

## 6. Önemli Kod Parçaları ve Açıklamaları

[Projedeki en kritik 2-3 kod bloğunu seç.]
- Kodu olduğu gibi, değiştirmeden kod bloğu içinde göster (dil etiketiyle: ```python, ```js vb.)
- Hemen altında ne yaptığını Türkçe ile 3-5 cümle açıkla
- Neden bu şekilde yazıldığına dair tasarım kararını da belirt

---



## 8. Kurulum ve Çalıştırma

[Projeyi sıfırdan çalıştırmak için gereken adımlar.]

**Ön Koşullar:**
- Gerekli yazılım ve sürümler

**Kurulum Adımları:**

```bash
# Adım adım komutlar buraya
```

---

## FORMAT KURALLARI — KESİNLİKLE UYULMASI ZORUNLU

1. **BAŞLIKLAR:** Ana bölümler `## N. Başlık` formatında. Alt başlıklar `### Alt Başlık`.
2. **LİSTELER:** Her madde ayrı satırda. Madde sonlarına nokta koy. Maddeler arası boş satır bırakma.
3. **KOD BLOKLARI:** Her kod ```` ```dil ```` ile başlayıp ```` ``` ```` ile bitsin. Dil etiketi zorunlu.
4. **TABLO:** Markdown tablo formatını kullan (| Sütun | Sütun |).
5. **DİL:** Türkçe yaz. ğ, ş, ı, ü, ö, ç karakterlerini doğru kullan. Yabancı terim kullanmak zorundaysan ilk geçişte parantez içinde İngilizce'sini yaz.
6. **UZUNLUK:** Toplam 2000-3000 kelime. Fazlasına gerek yok, azı da olmasın.
7. **GİRİŞ YOK:** "Merhaba", "Tabii ki", "Elbette" gibi giriş cümleleri YASAK. Direkt `## 1. Projenin Genel Amacı` ile başla.
8. **VARSAYIM YOK:** Sadece codebase'de gördüklerini yaz. Kodda yoksa uydurma, tahmin etme.
9. **GÜVENLİK/PERFORMANS BÖLÜMÜ EKLEME:** Senden istenmeyen bölüm ekleme.

---

## ANALİZ EDİLECEK CODEBASE:

{codebase}
"""

        print("🧠 Gemini analiz ediyor...")
        try:
            response = model.generate_content(
                prompt,
                request_options={"timeout": 180}  # 3 dakikaya kadar bekle
            )

            # Bitiş sebebini kontrol et (1 = STOP = başarılı)
            if response.candidates and response.candidates[0].finish_reason != 1:
                reason = response.candidates[0].finish_reason
                print(f"⚠️ Gemini cevabı bitiremedi. Sebep kodu: {reason}")
                return f"Gemini bu analizi tamamlayamadı (Sebep kodu: {reason}). Daha küçük bir proje ile deneyin."

            # Parçaları birleştir
            full_text = ""
            for part in response.candidates[0].content.parts:
                if hasattr(part, 'text'):
                    full_text += part.text

            if not full_text:
                return "Gemini boş bir cevap döndü. Lütfen tekrar deneyin."

            print("✨ Rapor başarıyla oluşturuldu!")
            return full_text

        except Exception as e:
            print(f"❌ Gemini API Hatası: {str(e)}")
            return f"Analiz sırasında bir hata oluştu: {str(e)}"