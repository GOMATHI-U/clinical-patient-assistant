
from pathlib import Path
from app.document import extract_document, split_into_chunks

# Change this to the path of a test medical report.
file_path = Path("sample_report.pdf")

if not file_path.exists():
    raise FileNotFoundError(file_path)

text, route = extract_document(
    file_path.name,
    file_path.read_bytes()
)

print("\nEXTRACTION ROUTE:")
print(route)

print("\nEXTRACTED TEXT:")
print(text)

print("\nCHUNKS:")
chunks = split_into_chunks(text)

for index, chunk in enumerate(chunks, start=1):
    print(f"\n--- CHUNK {index} ---")
    print(chunk)
