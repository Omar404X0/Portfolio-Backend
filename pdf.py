from pypdf import PdfReader 
import os 
from pathlib import Path
def pdf():
    folder = Path(__file__).parent                      
    reader = PdfReader(folder / "data" / "omar.pdf")    

    size = 30
    overlap = 10

    text = '' 
    for page in reader.pages:
        text += page.extract_text()

    all_words= text.split() 
    parts = [] 

    for start in range(0,max(1,len(all_words) -overlap),size - overlap) :
        part_words = all_words[start : start+size]
        parts.append(" ".join(part_words))
    return parts

if __name__ == "__main__":
    parts = pdf()
    print(len(parts))
    print(parts[0])