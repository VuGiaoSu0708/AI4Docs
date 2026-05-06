from marker.converters.pdf import PdfConverter
from marker.models import create_model_dict
import json

model_dict = create_model_dict()
converter = PdfConverter(
    artifact_dict=model_dict,
    renderer="marker.renderers.markdown.MarkdownRenderer",
    config={"disable_ocr": True}
)
md_output = converter("/app/storage/documents/9ff46d46-6ad6-4df3-a58a-f64dc4881854_WirelessComm_Chp1-16_March32020.pdf")

with open("/tmp/marker_output.md", "w", encoding="utf-8") as f:
    f.write(md_output.markdown)

with open("/tmp/marker_metadata.json", "w", encoding="utf-8") as f:
    json.dump(md_output.metadata, f, indent=2, default=str)

print("DONE")
print("Markdown length:", len(md_output.markdown))
print("TOC entries:", len(md_output.metadata.get("table_of_contents", [])))
