/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * Post export utilities — download/copy handlers for various formats.
 */

import jsPDF from 'jspdf';
import { Document, Paragraph, TextRun, HeadingLevel, Packer } from 'docx';
import { Post } from '../services/postService';

/** Trigger a browser download from a Blob. */
function downloadBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}

/**
 * Strip markdown formatting for social media platforms.
 * Removes headings, bold/italic markers, links, code blocks, images, etc.
 * Platforms like LinkedIn and Facebook do not render markdown.
 */
export function stripMarkdownForSocial(markdown: string): string {
  return markdown
    // Remove code blocks (``` ... ```)
    .replace(/```[\s\S]*?```/g, '')
    // Remove headings – keep text
    .replace(/^#{1,6}\s+/gm, '')
    // Remove images ![alt](url)
    .replace(/!\[([^\]]*)\]\([^)]+\)/g, '')
    // Convert links [text](url) → text
    .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1')
    // Remove bold **text** / __text__
    .replace(/\*\*([^*]+)\*\*/g, '$1')
    .replace(/__([^_]+)__/g, '$1')
    // Remove italic *text* / _text_
    .replace(/\*([^*]+)\*/g, '$1')
    .replace(/(?<![\w])_([^_]+)_(?![\w])/g, '$1')
    // Remove inline code
    .replace(/`([^`]+)`/g, '$1')
    // Convert bullet lists to • 
    .replace(/^[\s]*[-*+]\s+/gm, '• ')
    // Remove horizontal rules
    .replace(/^[-*_]{3,}$/gm, '')
    // Collapse 3+ blank lines to 2
    .replace(/\n{3,}/g, '\n\n')
    .trim();
}

/** Copy content as raw markdown. Returns `true` on success. */
export function copyContent(post: Post): boolean {
  if (!post.bodyMd) return false;
  navigator.clipboard.writeText(post.bodyMd);
  return true;
}

/** Download post as `.md` file. */
export function downloadMarkdown(post: Post) {
  if (!post.bodyMd) return;
  const blob = new Blob([post.bodyMd], { type: 'text/markdown' });
  downloadBlob(blob, `${post.slug || 'post'}.md`);
}

/** Download post as a self-contained `.html` file. */
export function downloadHTML(post: Post) {
  if (!post.bodyMd) return;

  const htmlContent = `<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>${post.title || 'Untitled Post'}</title>
    <meta name="description" content="${post.metaDescription || ''}">
    ${post.keywords ? `<meta name="keywords" content="${post.keywords.join(', ')}">` : ''}
    <style>
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
            line-height: 1.6;
            max-width: 800px;
            margin: 0 auto;
            padding: 2rem;
            color: #333;
        }
        h1, h2, h3 { margin-top: 2rem; margin-bottom: 1rem; }
        h1 { font-size: 2.5rem; }
        h2 { font-size: 2rem; }
        h3 { font-size: 1.5rem; }
        p { margin-bottom: 1rem; }
        code { background: #f4f4f4; padding: 0.2rem 0.4rem; border-radius: 3px; }
        pre { background: #f4f4f4; padding: 1rem; border-radius: 5px; overflow-x: auto; }
    </style>
</head>
<body>
    <article>
        <h1>${post.title || 'Untitled Post'}</h1>
        <div class="content">
${post.bodyMd
  .split('\n')
  .map(line => {
    if (line.startsWith('# ')) return `<h1>${line.substring(2)}</h1>`;
    if (line.startsWith('## ')) return `<h2>${line.substring(3)}</h2>`;
    if (line.startsWith('### ')) return `<h3>${line.substring(4)}</h3>`;
    if (line.trim() === '') return '<br>';
    return `<p>${line}</p>`;
  })
  .join('\n')}
        </div>
    </article>
</body>
</html>`;

  const blob = new Blob([htmlContent], { type: 'text/html' });
  downloadBlob(blob, `${post.slug || 'post'}.html`);
}

/** Download post as plain `.txt` (strips markdown formatting). */
export function downloadTXT(post: Post) {
  if (!post.bodyMd) return;

  const plainText = post.bodyMd
    .replace(/^#{1,6}\s+/gm, '')
    .replace(/\*\*/g, '')
    .replace(/\*/g, '')
    .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1')
    .replace(/`/g, '');

  const blob = new Blob([plainText], { type: 'text/plain' });
  downloadBlob(blob, `${post.slug || 'post'}.txt`);
}

/** Copy post content as plain text (stripped markdown) to clipboard. Returns `true` on success. */
export function copyPlainText(post: Post): boolean {
  if (!post.bodyMd) return false;
  const plainText = post.bodyMd
    .replace(/^#{1,6}\s+/gm, '')
    .replace(/\*\*/g, '')
    .replace(/\*/g, '')
    .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1')
    .replace(/`/g, '');
  navigator.clipboard.writeText(plainText);
  return true;
}

/** Copy post content as HTML to clipboard. Returns `true` on success. */
export function copyHTML(post: Post): boolean {
  if (!post.bodyMd) return false;

  const htmlContent = post.bodyMd
    .split('\n')
    .map(line => {
      if (line.startsWith('# ')) return `<h1>${line.substring(2)}</h1>`;
      if (line.startsWith('## ')) return `<h2>${line.substring(3)}</h2>`;
      if (line.startsWith('### ')) return `<h3>${line.substring(4)}</h3>`;
      if (line.trim() === '') return '';
      return `<p>${line}</p>`;
    })
    .join('\n');

  navigator.clipboard.writeText(htmlContent);
  return true;
}

/** Download post as `.pdf`. */
export function downloadPDF(post: Post) {
  if (!post.bodyMd) return;

  const doc = new jsPDF();
  const pageWidth = doc.internal.pageSize.getWidth();
  const pageHeight = doc.internal.pageSize.getHeight();
  const margin = 20;
  const maxLineWidth = pageWidth - margin * 2;
  let yPosition = margin;

  const addText = (
    text: string,
    fontSize: number,
    fontStyle: 'normal' | 'bold' = 'normal',
    lineHeight: number = 7
  ) => {
    doc.setFontSize(fontSize);
    doc.setFont('helvetica', fontStyle);
    const lines = doc.splitTextToSize(text, maxLineWidth);
    for (const line of lines) {
      if (yPosition + lineHeight > pageHeight - margin) {
        doc.addPage();
        yPosition = margin;
      }
      doc.text(line, margin, yPosition);
      yPosition += lineHeight;
    }
  };

  // Title
  addText(post.title || 'Untitled Post', 20, 'bold', 10);
  yPosition += 5;

  // Metadata
  doc.setFontSize(10);
  doc.setTextColor(100, 100, 100);
  doc.text(`Created: ${new Date(post.createdAt).toLocaleDateString()}`, margin, yPosition);
  yPosition += 6;

  if (post.wordCount > 0) {
    doc.text(`Word Count: ${post.wordCount}`, margin, yPosition);
    yPosition += 6;
  }

  if (post.metaDescription) {
    doc.text('Description:', margin, yPosition);
    yPosition += 5;
    doc.setTextColor(80, 80, 80);
    addText(post.metaDescription, 9, 'normal', 5);
    yPosition += 5;
  }

  // Separator
  yPosition += 5;
  doc.setDrawColor(200, 200, 200);
  doc.line(margin, yPosition, pageWidth - margin, yPosition);
  yPosition += 10;
  doc.setTextColor(0, 0, 0);

  // Content
  const lines = post.bodyMd.split('\n');
  for (const line of lines) {
    if (line.trim() === '') {
      yPosition += 4;
      continue;
    }
    if (line.startsWith('### ')) {
      yPosition += 5;
      addText(line.substring(4), 14, 'bold', 8);
      yPosition += 2;
    } else if (line.startsWith('## ')) {
      yPosition += 7;
      addText(line.substring(3), 16, 'bold', 9);
      yPosition += 3;
    } else if (line.startsWith('# ')) {
      yPosition += 10;
      addText(line.substring(2), 18, 'bold', 10);
      yPosition += 5;
    } else {
      const cleanText = line
        .replace(/\*\*([^*]+)\*\*/g, '$1')
        .replace(/\*([^*]+)\*/g, '$1')
        .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1')
        .replace(/`([^`]+)`/g, '$1');
      addText(cleanText, 11, 'normal', 6);
    }
  }

  doc.save(`${post.slug || 'post'}.pdf`);
}

/** Download post as `.docx`. */
export async function downloadDOCX(post: Post) {
  if (!post.bodyMd) return;

  const children: Paragraph[] = [];

  // Title
  children.push(
    new Paragraph({
      text: post.title || 'Untitled Post',
      heading: HeadingLevel.HEADING_1,
      spacing: { after: 200 },
    })
  );

  // Metadata
  const metadataText = [
    `Created: ${new Date(post.createdAt).toLocaleDateString()}`,
    post.wordCount > 0 ? `Word Count: ${post.wordCount}` : null,
  ]
    .filter(Boolean)
    .join(' | ');

  children.push(
    new Paragraph({
      children: [new TextRun({ text: metadataText, size: 20, color: '666666' })],
      spacing: { after: 100 },
    })
  );

  if (post.metaDescription) {
    children.push(
      new Paragraph({
        children: [
          new TextRun({ text: 'Description: ', bold: true, size: 22 }),
          new TextRun({ text: post.metaDescription, size: 22, color: '555555' }),
        ],
        spacing: { after: 200 },
      })
    );
  }

  // Separator
  children.push(
    new Paragraph({
      text: '',
      spacing: { after: 200 },
      border: { bottom: { color: 'CCCCCC', space: 1, style: 'single', size: 6 } },
    })
  );

  // Content
  const lines = post.bodyMd.split('\n');
  for (const line of lines) {
    if (line.trim() === '') {
      children.push(new Paragraph({ text: '' }));
      continue;
    }

    if (line.startsWith('### ')) {
      children.push(
        new Paragraph({
          text: line.substring(4),
          heading: HeadingLevel.HEADING_3,
          spacing: { before: 200, after: 100 },
        })
      );
    } else if (line.startsWith('## ')) {
      children.push(
        new Paragraph({
          text: line.substring(3),
          heading: HeadingLevel.HEADING_2,
          spacing: { before: 300, after: 150 },
        })
      );
    } else if (line.startsWith('# ')) {
      children.push(
        new Paragraph({
          text: line.substring(2),
          heading: HeadingLevel.HEADING_1,
          spacing: { before: 400, after: 200 },
        })
      );
    } else {
      const textRuns: TextRun[] = [];
      let remainingText = line;

      while (remainingText.length > 0) {
        const boldMatch = remainingText.match(/\*\*([^*]+)\*\*/);
        const italicMatch = remainingText.match(/(?<!\*)\*(?!\*)([^*]+)\*(?!\*)/);
        const linkMatch = remainingText.match(/\[([^\]]+)\]\([^)]+\)/);
        const codeMatch = remainingText.match(/`([^`]+)`/);

        const matches = [
          { type: 'bold', match: boldMatch, index: boldMatch?.index ?? Infinity },
          { type: 'italic', match: italicMatch, index: italicMatch?.index ?? Infinity },
          { type: 'link', match: linkMatch, index: linkMatch?.index ?? Infinity },
          { type: 'code', match: codeMatch, index: codeMatch?.index ?? Infinity },
        ];

        const earliest = matches.reduce((prev, curr) => (curr.index < prev.index ? curr : prev));

        if (earliest.index === Infinity) {
          if (remainingText.length > 0) {
            textRuns.push(new TextRun({ text: remainingText }));
          }
          break;
        }

        if (earliest.index > 0) {
          textRuns.push(new TextRun({ text: remainingText.substring(0, earliest.index) }));
        }

        if (earliest.type === 'bold' && earliest.match) {
          textRuns.push(new TextRun({ text: earliest.match[1], bold: true }));
          remainingText = remainingText.substring(earliest.index + earliest.match[0].length);
        } else if (earliest.type === 'italic' && earliest.match) {
          textRuns.push(new TextRun({ text: earliest.match[1], italics: true }));
          remainingText = remainingText.substring(earliest.index + earliest.match[0].length);
        } else if (earliest.type === 'link' && earliest.match) {
          textRuns.push(new TextRun({ text: earliest.match[1], color: '0000FF', underline: {} }));
          remainingText = remainingText.substring(earliest.index + earliest.match[0].length);
        } else if (earliest.type === 'code' && earliest.match) {
          textRuns.push(
            new TextRun({ text: earliest.match[1], font: 'Courier New', shading: { fill: 'F4F4F4' } })
          );
          remainingText = remainingText.substring(earliest.index + earliest.match[0].length);
        }
      }

      children.push(
        new Paragraph({
          children: textRuns.length > 0 ? textRuns : [new TextRun({ text: line })],
          spacing: { after: 120 },
        })
      );
    }
  }

  const docFile = new Document({ sections: [{ properties: {}, children }] });
  const blob = await Packer.toBlob(docFile);
  downloadBlob(blob, `${post.slug || 'post'}.docx`);
}
