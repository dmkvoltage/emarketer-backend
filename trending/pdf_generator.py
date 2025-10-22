from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, PageBreak,
    Table, TableStyle, Image, KeepTogether
)
from reportlab.pdfgen import canvas
from io import BytesIO
from datetime import datetime
import logging
import textwrap

logger = logging.getLogger(__name__)


class PDFReportGenerator:
    """Generate comprehensive PDF reports for trending content"""
    
    def __init__(self):
        self.styles = getSampleStyleSheet()
        self.setup_custom_styles()
    
    def setup_custom_styles(self):
        """Create custom paragraph styles"""
        # Title style
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#1a1a1a'),
            spaceAfter=30,
            alignment=TA_CENTER,
            fontName='Helvetica-Bold'
        ))
        
        # Subtitle style
        self.styles.add(ParagraphStyle(
            name='CustomSubtitle',
            parent=self.styles['Heading2'],
            fontSize=16,
            textColor=colors.HexColor('#4a4a4a'),
            spaceAfter=20,
            spaceBefore=20,
            fontName='Helvetica-Bold'
        ))
        
        # Item title style
        self.styles.add(ParagraphStyle(
            name='ItemTitle',
            parent=self.styles['Heading3'],
            fontSize=14,
            textColor=colors.HexColor('#2c5aa0'),
            spaceAfter=10,
            spaceBefore=15,
            fontName='Helvetica-Bold'
        ))
        
        # Content style
        self.styles.add(ParagraphStyle(
            name='ContentBody',
            parent=self.styles['BodyText'],
            fontSize=10,
            alignment=TA_JUSTIFY,
            spaceAfter=10,
            leading=14
        ))
        
        # Metadata style
        self.styles.add(ParagraphStyle(
            name='Metadata',
            parent=self.styles['Normal'],
            fontSize=9,
            textColor=colors.HexColor('#666666'),
            spaceAfter=5,
            fontName='Helvetica-Oblique'
        ))
    
    def generate_category_report(self, category, items, report_date):
        """Generate a comprehensive PDF report for a category"""
        try:
            buffer = BytesIO()
            
            # Create PDF document
            doc = SimpleDocTemplate(
                buffer,
                pagesize=letter,
                rightMargin=0.75*inch,
                leftMargin=0.75*inch,
                topMargin=1*inch,
                bottomMargin=0.75*inch,
                title=f"{category.name} Trends - {report_date}",
                author="Trending Aggregator System"
            )
            
            # Container for PDF elements
            story = []
            
            # Add header
            story.extend(self._create_header(category, report_date, items.count()))
            
            # Add table of contents
            story.extend(self._create_toc(items))
            story.append(PageBreak())
            
            # Add each trending item
            for idx, item in enumerate(items, 1):
                story.extend(self._create_item_section(item, idx))
                
                # Add page break after every 2-3 items to avoid overcrowding
                if idx % 2 == 0 and idx < items.count():
                    story.append(PageBreak())
            
            # Add footer with summary stats
            story.append(PageBreak())
            story.extend(self._create_summary(items, category))
            
            # Build PDF
            doc.build(story, onFirstPage=self._add_page_number, onLaterPages=self._add_page_number)
            
            pdf_content = buffer.getvalue()
            buffer.close()
            
            logger.info(f"Generated PDF for {category.name}: {len(pdf_content)} bytes")
            return pdf_content
        
        except Exception as e:
            logger.error(f"Error generating PDF for {category.name}: {str(e)}", exc_info=True)
            return None
    
    def _create_header(self, category, report_date, item_count):
        """Create report header"""
        elements = []
        
        # Main title
        title = Paragraph(
            f"<b>{category.name.upper()}</b><br/>TRENDING REPORT",
            self.styles['CustomTitle']
        )
        elements.append(title)
        elements.append(Spacer(1, 0.2*inch))
        
        # Subtitle with date
        subtitle = Paragraph(
            f"Daily Trends Collection for {report_date.strftime('%B %d, %Y')}",
            self.styles['CustomSubtitle']
        )
        elements.append(subtitle)
        elements.append(Spacer(1, 0.1*inch))
        
        # Summary info
        summary_text = f"<i>This report contains {item_count} trending items collected from multiple sources across the internet.</i>"
        summary = Paragraph(summary_text, self.styles['Metadata'])
        elements.append(summary)
        elements.append(Spacer(1, 0.3*inch))
        
        # Horizontal line
        elements.append(self._create_horizontal_line())
        elements.append(Spacer(1, 0.2*inch))
        
        return elements
    
    def _create_toc(self, items):
        """Create table of contents"""
        elements = []
        
        toc_title = Paragraph("<b>TABLE OF CONTENTS</b>", self.styles['Heading2'])
        elements.append(toc_title)
        elements.append(Spacer(1, 0.2*inch))
        
        # Create TOC entries
        toc_data = []
        for idx, item in enumerate(items[:50], 1):  # Limit TOC to 50 items
            title = self._clean_text(item.title)[:80]
            source = item.source.name if item.source else "Unknown"
            toc_data.append([
                f"{idx}.",
                Paragraph(f"<b>{title}</b>", self.styles['Normal']),
                Paragraph(f"<i>{source}</i>", self.styles['Metadata'])
            ])
        
        if toc_data:
            toc_table = Table(toc_data, colWidths=[0.5*inch, 5*inch, 1.5*inch])
            toc_table.setStyle(TableStyle([
                ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
                ('ALIGN', (1, 0), (1, -1), 'LEFT'),
                ('ALIGN', (2, 0), (2, -1), 'RIGHT'),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('FONTSIZE', (0, 0), (-1, -1), 9),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ]))
            elements.append(toc_table)
        
        elements.append(Spacer(1, 0.2*inch))
        return elements
    
    def _create_item_section(self, item, index):
        """Create a section for each trending item"""
        elements = []
        
        # Item number and title
        title_text = f"{index}. {self._clean_text(item.title)}"
        title = Paragraph(title_text, self.styles['ItemTitle'])
        elements.append(KeepTogether([title]))
        
        # Metadata line
        metadata_parts = []
        if item.source:
            metadata_parts.append(f"<b>Source:</b> {item.source.name}")
        if item.author:
            metadata_parts.append(f"<b>Author:</b> {self._clean_text(item.author)}")
        if item.publication_date:
            metadata_parts.append(f"<b>Published:</b> {item.publication_date.strftime('%Y-%m-%d %H:%M')}")
        
        if metadata_parts:
            metadata = Paragraph(" | ".join(metadata_parts), self.styles['Metadata'])
            elements.append(metadata)
        
        # URL
        if item.original_url:
            url_text = f'<b>URL:</b> <link href="{item.original_url}">{item.original_url[:80]}...</link>'
            url_para = Paragraph(url_text, self.styles['Metadata'])
            elements.append(url_para)
        
        elements.append(Spacer(1, 0.15*inch))
        
        # Summary/Description
        if item.summary:
            summary_text = self._clean_text(item.summary)[:1000]
            summary = Paragraph(f"<b>Summary:</b><br/>{summary_text}", self.styles['ContentBody'])
            elements.append(summary)
            elements.append(Spacer(1, 0.1*inch))
        
        # Full content
        if item.full_content and len(item.full_content) > len(item.summary or ''):
            content_text = self._clean_text(item.full_content)[:5000]  # Limit to 5000 chars
            
            # Split into paragraphs for better readability
            paragraphs = content_text.split('\n')
            for para in paragraphs[:20]:  # Limit to 20 paragraphs
                if para.strip():
                    p = Paragraph(para.strip(), self.styles['ContentBody'])
                    elements.append(p)
        
        # Engagement metrics
        metrics = []
        if item.trending_score:
            metrics.append(f"Score: {item.trending_score}")
        if item.view_count:
            metrics.append(f"Views: {item.view_count:,}")
        if item.engagement_count:
            metrics.append(f"Engagement: {item.engagement_count:,}")
        
        if metrics:
            metrics_text = " | ".join(metrics)
            metrics_para = Paragraph(f"<i>{metrics_text}</i>", self.styles['Metadata'])
            elements.append(Spacer(1, 0.1*inch))
            elements.append(metrics_para)
        
        # Divider
        elements.append(Spacer(1, 0.2*inch))
        elements.append(self._create_horizontal_line())
        elements.append(Spacer(1, 0.2*inch))
        
        return elements
    
    def _create_summary(self, items, category):
        """Create summary statistics page"""
        elements = []
        
        summary_title = Paragraph("<b>REPORT SUMMARY</b>", self.styles['Heading2'])
        elements.append(summary_title)
        elements.append(Spacer(1, 0.2*inch))
        
        # Calculate statistics
        total_items = items.count()
        sources = items.values_list('source__name', flat=True).distinct()
        total_sources = len([s for s in sources if s])
        
        avg_score = items.aggregate(avg_score=models.Avg('trending_score'))['avg_score'] or 0
        
        # Create summary table
        summary_data = [
            ['Metric', 'Value'],
            ['Total Items', str(total_items)],
            ['Unique Sources', str(total_sources)],
            ['Average Trending Score', f"{avg_score:.2f}"],
            ['Category', category.name],
            ['Generated On', datetime.now().strftime('%Y-%m-%d %H:%M:%S')],
        ]
        
        summary_table = Table(summary_data, colWidths=[3*inch, 3*inch])
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4a4a4a')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTSIZE', (0, 1), (-1, -1), 10),
            ('PADDING', (0, 0), (-1, -1), 8),
        ]))
        
        elements.append(summary_table)
        elements.append(Spacer(1, 0.3*inch))
        
        # Add sources list
        if sources:
            sources_title = Paragraph("<b>Sources Included:</b>", self.styles['Heading3'])
            elements.append(sources_title)
            elements.append(Spacer(1, 0.1*inch))
            
            sources_list = ", ".join([s for s in sources if s][:20])
            sources_para = Paragraph(sources_list, self.styles['ContentBody'])
            elements.append(sources_para)
        
        return elements
    
    def _create_horizontal_line(self):
        """Create a horizontal line separator"""
        from reportlab.platypus import HRFlowable
        return HRFlowable(width="100%", thickness=1, color=colors.HexColor('#cccccc'))
    
    def _clean_text(self, text):
        """Clean text for PDF generation"""
        if not text:
            return ""
        
        # Remove or escape XML/HTML special characters
        text = str(text)
        text = text.replace('&', '&amp;')
        text = text.replace('<', '&lt;')
        text = text.replace('>', '&gt;')
        text = text.replace('\r\n', '\n')
        text = text.replace('\r', '\n')
        
        # Remove multiple newlines
        while '\n\n\n' in text:
            text = text.replace('\n\n\n', '\n\n')
        
        return text.strip()
    
    def _add_page_number(self, canvas, doc):
        """Add page number to each page"""
        page_num = canvas.getPageNumber()
        text = f"Page {page_num}"
        canvas.saveState()
        canvas.setFont('Helvetica', 9)
        canvas.setFillColor(colors.grey)
        canvas.drawRightString(7.5*inch, 0.5*inch, text)
        canvas.restoreState()


# Import models for aggregation
from django.db import models