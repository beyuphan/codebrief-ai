from agent.reporter import ReportConverter

test_md = '''# Proje Genel Bakış

Bu proje, yapay zeka destekli bir kod analiz aracıdır. Aşağıda temel bileşenler açıklanmıştır.

## Kurulum Adımları

Projeyi çalıştırmak için aşağıdaki adımları izleyin:

1. Bağımlılıkları yükleyin
2. Ortam değişkenlerini ayarlayın
3. Sunucuyu başlatın

## Kod Örneği

```python
import os
from pathlib import Path

def analyze_project(root_dir: str) -> dict:
    """Proje dizinini analiz eder ve özet döndürür."""
    results = {}
    for path in Path(root_dir).rglob("*.py"):
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
            results[str(path)] = len(content.splitlines())
    return results

if __name__ == "__main__":
    root = os.getenv("PROJECT_ROOT", ".")
    summary = analyze_project(root)
    for file, lines in summary.items():
        print(f"{file}: {lines} satir")
```

## İkinci Kod Bloğu (JavaScript)

```javascript
async function fetchReport(projectId) {
    const response = await fetch(`/api/report/${projectId}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ format: "pdf" })
    });
    if (!response.ok) throw new Error("Rapor alınamadı");
    return await response.blob();
}
```

## Mimari Tablo

| Bileşen | Açıklama | Teknoloji |
|---------|----------|-----------|
| API  | REST sunucusu | Flask |
| LLM  | Analiz motoru | Gemini |
| PDF  | Rapor üretici | xhtml2pdf |

## Satır içi kod

Çalıştırmak için `python manage.py runserver` komutunu kullanın. `DEBUG=True` ile hata ayıklama etkinleştirilir.

## Sonuç

Proje başarıyla tamamlandı. Tüm bileşenler entegre edildi ve testler geçti.
'''

meta = {
    'student_name': 'Ahmet Yılmaz',
    'project_name': 'CodeBrief AI — Rapor Otomasyon Sistemi',
    'course_name': 'Yazılım Mühendisliği Projesi',
    'university_name': 'İstanbul Teknik Üniversitesi',
    'department_name': 'Bilgisayar Mühendisliği Bölümü',
}

rc = ReportConverter()
path = rc.convert_to_pdf(test_md, meta, 'test_dizgi_rapor.pdf')
print('Oluşturuldu:', path)
