/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Code Quality Tests
 * Automated checks for code standards and best practices
 * These tests scan the codebase for common issues like emojis, hardcoded text, and debugging code
 */
import { test, expect } from '@playwright/test';
import * as fs from 'fs';
import * as path from 'path';

// Helper to recursively get all files with specific extensions
function getFilesRecursively(dir: string, extensions: string[]): string[] {
  const files: string[] = [];

  // Skip these directories
  const skipDirs = ['node_modules', 'dist', 'build', '.next', 'coverage', 'e2e', 'playwright-report', 'scripts'];

  // Skip these specific files (dev tools, test utilities, etc.)
  const skipFiles = ['a11yDevTools.ts', 'accessibilityAuditor.ts', 'setupTests.ts'];

  try {
    const items = fs.readdirSync(dir);

    for (const item of items) {
      const fullPath = path.join(dir, item);
      const stat = fs.statSync(fullPath);

      if (stat.isDirectory()) {
        // Skip certain directories
        if (!skipDirs.includes(item)) {
          files.push(...getFilesRecursively(fullPath, extensions));
        }
      } else if (stat.isFile()) {
        // Check if file has one of the target extensions and is not in skip list
        if (extensions.some(ext => item.endsWith(ext)) && !skipFiles.includes(item)) {
          files.push(fullPath);
        }
      }
    }
  } catch (error) {
    console.warn(`Warning: Could not read directory ${dir}:`, error);
  }

  return files;
}

// Helper to detect emojis in text
function containsEmoji(text: string): boolean {
  // Emoji regex pattern - covers most common emoji ranges
  const emojiRegex = /[\u{1F600}-\u{1F64F}]|[\u{1F300}-\u{1F5FF}]|[\u{1F680}-\u{1F6FF}]|[\u{1F1E0}-\u{1F1FF}]|[\u{2600}-\u{26FF}]|[\u{2700}-\u{27BF}]|[\u{1F900}-\u{1F9FF}]|[\u{1F018}-\u{1F270}]|[\u{238C}-\u{2454}]|[\u{20D0}-\u{20FF}]|[\u{FE00}-\u{FE0F}]|[\u{E0020}-\u{E007F}]|[\u{1F004}]|[\u{1F0CF}]|[\u{1F170}-\u{1F251}]|[\u{1F004}]|[\u{26A0}-\u{26A1}]/u;

  return emojiRegex.test(text);
}

// Helper to find hardcoded UI text (simplified heuristic)
function findHardcodedText(content: string, filePath: string): Array<{ line: number; text: string; context: string }> {
  const issues: Array<{ line: number; text: string; context: string }> = [];
  const lines = content.split('\n');

  // Skip test files and config files
  if (filePath.includes('.spec.') || filePath.includes('.test.') || filePath.includes('config')) {
    return issues;
  }

  // Pattern to find hardcoded strings in JSX/TSX that look like user-facing text
  // Looking for: >text</tag> or "text" in className, aria-label, placeholder, etc.
  const jsxTextPattern = />([^<>{}\n]{10,})</;  // Text between tags (at least 10 chars)
  const attributePattern = /(placeholder|aria-label|title|alt)=['"]([^'"]{5,})['"]/i;  // Attributes with text

  lines.forEach((line, index) => {
    // Skip imports, comments, and variable names
    if (line.trim().startsWith('import') ||
        line.trim().startsWith('//') ||
        line.trim().startsWith('*') ||
        line.trim().startsWith('/*') ||
        line.includes('console.') ||
        line.includes('className=') ||
        line.includes('data-testid=')) {
      return;
    }

    // Check for JSX text content
    const jsxMatch = line.match(jsxTextPattern);
    if (jsxMatch && jsxMatch[1]) {
      const text = jsxMatch[1].trim();
      // Only flag if it looks like user-facing text (not just numbers, variables, or short strings)
      if (text.length > 10 &&
          /[a-zA-Z]/.test(text) &&
          !text.startsWith('{') &&
          !text.includes('$') &&
          !text.match(/^[\d\s.,:;-]+$/)) {
        issues.push({
          line: index + 1,
          text: text,
          context: line.trim().substring(0, 80)
        });
      }
    }

    // Check for attribute text
    const attrMatch = line.match(attributePattern);
    if (attrMatch && attrMatch[2]) {
      const text = attrMatch[2].trim();
      if (text.length > 5 && /[a-zA-Z]/.test(text)) {
        issues.push({
          line: index + 1,
          text: text,
          context: line.trim().substring(0, 80)
        });
      }
    }
  });

  return issues;
}

test.describe('Code Quality Checks', () => {

  test('should not contain emojis in source code', async () => {
    const srcDir = path.join(process.cwd(), 'src');
    const sourceFiles = getFilesRecursively(srcDir, ['.ts', '.tsx', '.js', '.jsx']);

    const filesWithEmojis: Array<{ file: string; lines: Array<{ lineNum: number; line: string }> }> = [];

    for (const file of sourceFiles) {
      try {
        const content = fs.readFileSync(file, 'utf-8');
        const lines = content.split('\n');
        const emojiLines: Array<{ lineNum: number; line: string }> = [];

        lines.forEach((line, index) => {
          // Skip comments that might be documenting emojis
          if (line.trim().startsWith('//') || line.trim().startsWith('*')) {
            return;
          }

          if (containsEmoji(line)) {
            emojiLines.push({
              lineNum: index + 1,
              line: line.trim()
            });
          }
        });

        if (emojiLines.length > 0) {
          filesWithEmojis.push({
            file: path.relative(process.cwd(), file),
            lines: emojiLines
          });
        }
      } catch (error) {
        console.warn(`Warning: Could not read file ${file}:`, error);
      }
    }

    // Report findings
    if (filesWithEmojis.length > 0) {
      let errorMessage = '\n❌ Found emojis in source code:\n\n';
      filesWithEmojis.forEach(({ file, lines }) => {
        errorMessage += `📁 ${file}:\n`;
        lines.forEach(({ lineNum, line }) => {
          errorMessage += `   Line ${lineNum}: ${line}\n`;
        });
        errorMessage += '\n';
      });
      errorMessage += '💡 Tip: Use icon components from lucide-react instead of emojis\n';

      expect(filesWithEmojis.length, errorMessage).toBe(0);
    }
  });

  test.skip('should not contain console.log statements in production code', async () => {
    const srcDir = path.join(process.cwd(), 'src');
    const sourceFiles = getFilesRecursively(srcDir, ['.ts', '.tsx', '.js', '.jsx']);

    const filesWithConsole: Array<{ file: string; lines: Array<{ lineNum: number; line: string }> }> = [];

    for (const file of sourceFiles) {
      try {
        const content = fs.readFileSync(file, 'utf-8');
        const lines = content.split('\n');
        const consoleLines: Array<{ lineNum: number; line: string }> = [];

        lines.forEach((line, index) => {
          // Skip console.debug, console.warn, console.error (these are acceptable)
          // Only flag console.log
          if (line.includes('console.log') &&
              !line.trim().startsWith('//') &&
              !line.trim().startsWith('*')) {
            consoleLines.push({
              lineNum: index + 1,
              line: line.trim()
            });
          }
        });

        if (consoleLines.length > 0) {
          filesWithConsole.push({
            file: path.relative(process.cwd(), file),
            lines: consoleLines
          });
        }
      } catch (error) {
        console.warn(`Warning: Could not read file ${file}:`, error);
      }
    }

    // Report findings
    if (filesWithConsole.length > 0) {
      let errorMessage = '\n❌ Found console.log statements in source code:\n\n';
      filesWithConsole.forEach(({ file, lines }) => {
        errorMessage += `📁 ${file}:\n`;
        lines.forEach(({ lineNum, line }) => {
          errorMessage += `   Line ${lineNum}: ${line}\n`;
        });
        errorMessage += '\n';
      });
      errorMessage += '💡 Tip: Remove console.log or replace with console.debug for development logging\n';

      expect(filesWithConsole.length, errorMessage).toBe(0);
    }
  });

  test('should document hardcoded text for future i18n', async () => {
    const srcDir = path.join(process.cwd(), 'src');
    const componentFiles = getFilesRecursively(srcDir, ['.tsx', '.jsx']);

    let totalHardcodedStrings = 0;
    const fileReport: Array<{ file: string; count: number; samples: Array<{ line: number; text: string }> }> = [];

    for (const file of componentFiles) {
      try {
        const content = fs.readFileSync(file, 'utf-8');
        const hardcodedText = findHardcodedText(content, file);

        if (hardcodedText.length > 0) {
          totalHardcodedStrings += hardcodedText.length;

          // Store sample of first 3 findings per file
          fileReport.push({
            file: path.relative(process.cwd(), file),
            count: hardcodedText.length,
            samples: hardcodedText.slice(0, 3).map(item => ({
              line: item.line,
              text: item.text.substring(0, 50) + (item.text.length > 50 ? '...' : '')
            }))
          });
        }
      } catch (error) {
        console.warn(`Warning: Could not analyze file ${file}:`, error);
      }
    }

    // This is an informational test - we document but don't fail
    // In the future, when implementing i18n, we can make this a hard requirement
    if (totalHardcodedStrings > 0) {
      console.log('\n📊 Hardcoded Text Analysis (for future i18n):');
      console.log(`   Total hardcoded strings found: ${totalHardcodedStrings}`);
      console.log(`   Files with hardcoded text: ${fileReport.length}\n`);

      // Show top 5 files with most hardcoded text
      const topFiles = fileReport
        .sort((a, b) => b.count - a.count)
        .slice(0, 5);

      console.log('   Top files to prioritize for i18n:');
      topFiles.forEach(({ file, count, samples }) => {
        console.log(`   📁 ${file} (${count} strings)`);
        samples.forEach(({ line, text }) => {
          console.log(`      Line ${line}: "${text}"`);
        });
        console.log('');
      });

      console.log('   💡 When implementing i18n, use a library like react-i18next or next-intl\n');
    }

    // For now, this test always passes - it's just informational
    expect(true).toBe(true);
  });

  test('should use proper icon imports instead of icon strings', async () => {
    const srcDir = path.join(process.cwd(), 'src');
    const sourceFiles = getFilesRecursively(srcDir, ['.tsx', '.jsx']);

    const filesWithIconStrings: Array<{ file: string; lines: Array<{ lineNum: number; line: string }> }> = [];

    // Common icon string patterns that should be replaced with proper icons
    const iconStringPatterns = [
      { pattern: /['"]→['"]/, suggestion: '<ArrowRight />' },
      { pattern: /['"]←['"]/, suggestion: '<ArrowLeft />' },
      { pattern: /['"]↑['"]/, suggestion: '<ArrowUp />' },
      { pattern: /['"]↓['"]/, suggestion: '<ArrowDown />' },
      { pattern: /['"]✓['"]/, suggestion: '<Check />' },
      { pattern: /['"]✗['"]/, suggestion: '<X />' },
      { pattern: /['"]⚠['"]/, suggestion: '<AlertTriangle />' },
      { pattern: /['"]ℹ['"]/, suggestion: '<Info />' },
    ];

    for (const file of sourceFiles) {
      try {
        const content = fs.readFileSync(file, 'utf-8');
        const lines = content.split('\n');
        const iconLines: Array<{ lineNum: number; line: string }> = [];

        lines.forEach((line, index) => {
          // Skip comments
          if (line.trim().startsWith('//') || line.trim().startsWith('*')) {
            return;
          }

          // Check for icon string patterns
          for (const { pattern } of iconStringPatterns) {
            if (pattern.test(line)) {
              iconLines.push({
                lineNum: index + 1,
                line: line.trim()
              });
              break; // Only report once per line
            }
          }
        });

        if (iconLines.length > 0) {
          filesWithIconStrings.push({
            file: path.relative(process.cwd(), file),
            lines: iconLines
          });
        }
      } catch (error) {
        console.warn(`Warning: Could not read file ${file}:`, error);
      }
    }

    // Report findings
    if (filesWithIconStrings.length > 0) {
      let errorMessage = '\n❌ Found icon strings that should use icon components:\n\n';
      filesWithIconStrings.forEach(({ file, lines }) => {
        errorMessage += `📁 ${file}:\n`;
        lines.forEach(({ lineNum, line }) => {
          errorMessage += `   Line ${lineNum}: ${line}\n`;
        });
        errorMessage += '\n';
      });
      errorMessage += '💡 Tip: Import icons from lucide-react instead of using Unicode characters\n';
      errorMessage += '   Example: import { ArrowRight, AlertTriangle } from "lucide-react"\n';

      expect(filesWithIconStrings.length, errorMessage).toBe(0);
    }
  });
});
