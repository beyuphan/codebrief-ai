import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
from dotenv import load_dotenv

from agent.analyzer import ProjectAnalyzer
from agent.reporter import ReportConverter

load_dotenv()

app = FastAPI(
    title="CodeBrief AI",
    description="Yapay Zeka Destekli Proje Raporu Oluşturucu",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ReportRequest(BaseModel):
    project_path: str
    student_name:    Optional[str] = ""
    project_name:    Optional[str] = ""
    course_name:     Optional[str] = ""
    university_name: Optional[str] = ""
    department_name: Optional[str] = ""
    logo_base64:     Optional[str] = ""


@app.get("/")
def read_root():
    return {"status": "CodeBrief AI Backend çalışıyor!", "version": "2.0.0"}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/generate-report")
async def generate_report(request: ReportRequest):
    """
    Verilen proje klasörünü analiz eder, Gemini ile rapor üretir ve PDF olarak kaydeder.
    """
    try:
        if not os.path.isdir(request.project_path):
            return {
                "status": "error",
                "message": f"Geçersiz proje yolu: {request.project_path}"
            }

        # 1. Kodu oku ve LLM ile analiz et
        analyzer = ProjectAnalyzer(request.project_path)
        report_md = analyzer.analyze_project()

        # Analiz başarısız olduysa (hata string'i döndü) PDF üretme
        if report_md.startswith("Analiz sırasında") or report_md.startswith("Gemini bu analizi"):
            return {"status": "error", "message": report_md}

        # 2. Proje adını belirle
        project_name = (request.project_name or os.path.basename(request.project_path)).strip()

        # 3. PDF dosya adı
        safe_name = "".join(c if c.isalnum() or c in " _-" else "_" for c in project_name)
        output_file = f"{safe_name}_Rapor.pdf"

        # 4. Metadata
        metadata = {
            "student_name":    request.student_name,
            "project_name":    project_name,
            "course_name":     request.course_name,
            "university_name": request.university_name,
            "department_name": request.department_name,
            "logo_base64":     request.logo_base64,
        }

        # 5. PDF üret
        converter = ReportConverter()
        final_path = converter.convert_to_pdf(report_md, metadata, output_file)

        return {
            "status":       "success",
            "file_path":    final_path,
            "project_name": project_name,
            "raw_markdown": report_md,
        }

    except Exception as e:
        print(f"❌ generate_report hatası: {e}")
        return {
            "status":  "error",
            "message": f"Sunucu hatası: {str(e)}"
        }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)