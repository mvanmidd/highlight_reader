"""
Highlight Reader CLI - Command-line interface for extracting highlighted text from macOS Preview PDF documents
"""

import click
from pathlib import Path
from typing import List, Optional
import logging
import sys

from .api import HighlightExtractor


def setup_logger(verbose_level: int = 0) -> logging.Logger:
    """Setup logger with appropriate level based on verbose flag."""
    logger = logging.getLogger('highlight_reader')

    # Remove existing handlers to avoid duplicates
    for handler in logger.handlers[:]:
        logger.removeHandler(handler)

    # Set up console handler
    handler = logging.StreamHandler(sys.stderr)
    formatter = logging.Formatter('%(levelname)s: %(message)s')
    handler.setFormatter(formatter)
    logger.addHandler(handler)

    # Set log level based on verbose flag
    if verbose_level == 0:
        logger.setLevel(logging.WARNING)
    elif verbose_level == 1:
        logger.setLevel(logging.INFO)
    elif verbose_level >= 2:
        logger.setLevel(logging.DEBUG)

    return logger


def find_pdf_files(path: str) -> List[str]:
    """Find all PDF files in a given path (file or directory)."""
    path_obj = Path(path)

    logger = logging.getLogger('highlight_reader')
    if path_obj.is_file() and path_obj.suffix.lower() == '.pdf':
        return [str(path_obj)]
    elif path_obj.is_dir():
        # Only look for PDFs directly in the directory (non-recursive)
        pdf_files = list(path_obj.glob("*.pdf"))
        logger.debug(f"Found {len(pdf_files)} PDF files in {path}")
        return [str(f) for f in pdf_files]
    else:
        raise click.BadParameter(f"Path must be a PDF file or directory: {path}")


@click.command()
@click.argument('path', type=click.Path(exists=True))
@click.option('--output', '-o', help='Output file to save results')
@click.option('--format', 'output_format',
              type=click.Choice(['text', 'json', 'csv'], case_sensitive=False),
              default='text', help='Output format')
@click.option('--verbose', '-v', count=True, help='Increase verbosity (-v for INFO, -vv for DEBUG)')
@click.option('--very-verbose', '-vv', is_flag=True, help='Include detailed metadata in output')
def main(path: str, output: Optional[str], output_format: str, verbose: int, very_verbose: bool):
    """
    Extract highlighted text from PDF documents created with macOS Preview.

    PATH: Path to a PDF file or directory containing PDF files
    """
    # Setup logging - use very_verbose flag to set DEBUG level
    effective_verbose = verbose + (2 if very_verbose else 0)
    logger = setup_logger(effective_verbose)

    extractor = HighlightExtractor()

    try:
        pdf_files = find_pdf_files(path)

        if not pdf_files:
            click.echo("No PDF files found in the specified path.")
            return

        logger.info(f"Found {len(pdf_files)} PDF file(s)")

        all_results = []

        for pdf_file in pdf_files:
            logger.info(f"Processing: {pdf_file}")

            try:
                result = extractor.process_pdf(pdf_file, verbose=very_verbose)
                all_results.append(result)

                if output_format == 'text':
                    click.echo(f"\n=== {Path(pdf_file).name} ===")
                    if result['highlighted_snippets']:
                        for i, snippet in enumerate(result['highlighted_snippets'], 1):
                            click.echo(f"{i}. {snippet}")
                    else:
                        click.echo("No highlights found.")
                elif output_format == 'json' and not output:
                    # JSON output will be handled after processing all files
                    pass
                elif output_format == 'csv' and not output:
                    import csv
                    import io
                    output_buffer = io.StringIO()
                    writer = csv.writer(output_buffer)
                    writer.writerow(['File', 'Page', 'Text', 'Author'])
                    for highlight in result['highlights']:
                        writer.writerow([
                            Path(result['file_path']).name,
                            highlight['page'],
                            highlight['text'],
                            highlight['author']
                        ])
                    click.echo(output_buffer.getvalue())

            except Exception as e:
                logger.error(f"Error processing {pdf_file}: {str(e)}")
                continue

        # Handle output to file
        if output:
            if output_format == 'json':
                import json
                with open(output, 'w') as f:
                    json.dump(all_results, f, indent=2)
                click.echo(f"Results saved to {output}")
            elif output_format == 'csv':
                import csv
                with open(output, 'w', newline='') as f:
                    writer = csv.writer(f)
                    writer.writerow(['File', 'Page', 'Text', 'Author'])
                    for result in all_results:
                        for highlight in result['highlights']:
                            writer.writerow([
                                Path(result['file_path']).name,
                                highlight['page'],
                                highlight['text'],
                                highlight['author']
                            ])
                click.echo(f"Results saved to {output}")
            else:  # text format
                with open(output, 'w') as f:
                    for result in all_results:
                        f.write(f"\n=== {Path(result['file_path']).name} ===\n")
                        if result['highlighted_snippets']:
                            for i, snippet in enumerate(result['highlighted_snippets'], 1):
                                f.write(f"{i}. {snippet}\n")
                        else:
                            f.write("No highlights found.\n")
                click.echo(f"Results saved to {output}")

        # Output JSON to stdout if requested
        if output_format == 'json' and not output:
            import json
            click.echo(json.dumps(all_results[0] if len(all_results) == 1 else all_results, indent=2))

        # Summary (only for text format)
        if output_format == 'text':
            total_highlights = sum(len(result['highlighted_snippets']) for result in all_results)
            click.echo(f"\nSummary: Found {total_highlights} highlights across {len(all_results)} PDF file(s)")

    except Exception as e:
        logger.error(f"Error: {str(e)}")
        raise click.Abort()


if __name__ == '__main__':
    main()