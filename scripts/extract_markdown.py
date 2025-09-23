#!/usr/bin/env python3
"""
Extract and save Markdown from PDF using Docling.
This script will convert your PDF to Markdown and save it to a .md file.
"""

import os
import sys
import time
from pathlib import Path
from docling.document_converter import DocumentConverter, PdfFormatOption
from docling.datamodel.base_models import InputFormat
from docling.datamodel.accelerator_options import AcceleratorDevice, AcceleratorOptions
from docling.datamodel.pipeline_options import PdfPipelineOptions


def convert_pdf_to_markdown(pdf_path: str, output_path: str = None):
    """Convert PDF to Markdown and save it."""
    
    if not os.path.exists(pdf_path):
        print(f"❌ Error: PDF file not found at {pdf_path}")
        return
    
    # Generate output path if not provided
    if output_path is None:
        pdf_stem = Path(pdf_path).stem
        output_path = f"{pdf_stem}.md"
    
    print(f"📚 Converting PDF to Markdown:")
    print(f"   Input:  {pdf_path}")
    print(f"   Output: {output_path}")
    
    # Setup Docling converter (same as in your main.py)
    accelerator_options = AcceleratorOptions(
        num_threads=8, device=AcceleratorDevice.AUTO
    )

    pipeline_options = PdfPipelineOptions()
    pipeline_options.accelerator_options = accelerator_options
    pipeline_options.do_ocr = True
    pipeline_options.do_table_structure = True
    pipeline_options.table_structure_options.do_cell_matching = True

    converter = DocumentConverter(
        format_options={
            InputFormat.PDF: PdfFormatOption(
                pipeline_options=pipeline_options,
            )
        }
    )
    
    # Convert PDF
    print("\n🔄 Processing PDF with Docling...")
    process_start = time.time()
    
    try:
        docling_doc = converter.convert(pdf_path).document
        process_time = time.time() - process_start
        print(f"✅ PDF processed successfully in {process_time:.2f} seconds")
        
        # Convert to Markdown
        print("🔄 Converting to Markdown format...")
        convert_start = time.time()
        markdown_text = docling_doc.export_to_markdown()
        convert_time = time.time() - convert_start
        print(f"✅ Markdown conversion complete in {convert_time:.2f} seconds")
        
        # Save to file
        print(f"💾 Saving Markdown to: {output_path}")
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(markdown_text)
        
        # Get file size and stats
        file_size = os.path.getsize(output_path)
        char_count = len(markdown_text)
        line_count = markdown_text.count('\n') + 1
        
        print(f"✅ Markdown file saved successfully!")
        print(f"📊 File statistics:")
        print(f"   📄 File size: {file_size:,} bytes")
        print(f"   📝 Characters: {char_count:,}")
        print(f"   📋 Lines: {line_count:,}")
        
        total_time = time.time() - process_start
        print(f"\n⏱️ Total processing time: {total_time:.2f} seconds")
        
        return output_path
        
    except Exception as e:
        print(f"❌ Error during conversion: {e}")
        return None


def main():
    if len(sys.argv) < 2:
        print("Usage: python extract_markdown.py <pdf_file> [output_file.md]")
        print("Examples:")
        print("  python extract_markdown.py document.pdf")
        print("  python extract_markdown.py document.pdf output.md")
        print("  python extract_markdown.py './files/PREDICTING MORTALITY IN BURN PATIENTS.pdf'")
        return
    
    pdf_path = sys.argv[1]
    output_path = sys.argv[2] if len(sys.argv) > 2 else None
    
    convert_pdf_to_markdown(pdf_path, output_path)


if __name__ == "__main__":
    main()