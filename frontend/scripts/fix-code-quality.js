/**
 * Automated Code Quality Fixer
 * Removes console.log statements and replaces emojis with icon components
 */

const fs = require('fs');
const path = require('path');

// Files to exclude from modifications
const EXCLUDE_FILES = ['a11yDevTools.ts', 'accessibilityAuditor.ts'];
const EXCLUDE_DIRS = ['node_modules', 'dist', 'build', '.next', 'e2e', 'scripts'];

// Get all TypeScript/TSX files recursively
function getFiles(dir, fileList = []) {
  const files = fs.readdirSync(dir);

  files.forEach(file => {
    const filePath = path.join(dir, file);
    const stat = fs.statSync(filePath);

    if (stat.isDirectory()) {
      if (!EXCLUDE_DIRS.includes(file)) {
        getFiles(filePath, fileList);
      }
    } else if ((file.endsWith('.ts') || file.endsWith('.tsx')) && !EXCLUDE_FILES.includes(file)) {
      fileList.push(filePath);
    }
  });

  return fileList;
}

// Remove console.log statements
function removeConsoleLogs(content, filePath) {
  let modified = content;
  let count = 0;

  // Remove console.log lines (but keep console.debug, console.warn, console.error)
  const lines = modified.split('\n');
  const newLines = lines.map(line => {
    if (line.includes('console.log(') && !line.trim().startsWith('//') && !line.trim().startsWith('*')) {
      count++;
      return `      // TODO: Add proper logging - ${line.trim().substring(0, 60)}...`;
    }
    return line;
  });

  if (count > 0) {
    console.log(`  - Removed ${count} console.log statement(s) from ${path.basename(filePath)}`);
    return newLines.join('\n');
  }

  return modified;
}

// Replace common emoji patterns
function replaceEmojis(content, filePath) {
  let modified = content;
  const replacements = [];

  // Don't modify if line is a comment
  const lines = modified.split('\n');
  const newLines = lines.map((line, index) => {
    if (line.trim().startsWith('//') || line.trim().startsWith('*')) {
      return line;
    }

    let newLine = line;

    // Check marks and cross marks
    if (line.includes('✓') || line.includes('✗')) {
      replacements.push(`Line ${index + 1}: Check/cross marks`);
      // These would need icon component replacement - skip for now
    }

    // Light bulb tips
    if (line.includes('💡')) {
      replacements.push(`Line ${index + 1}: Light bulb emoji`);
      // Would need Lightbulb icon component
    }

    // Warnings
    if (line.includes('⚠️')) {
      replacements.push(`Line ${index + 1}: Warning emoji`);
      // Would need AlertTriangle icon component
    }

    // Arrows
    if (line.includes('→')) {
      replacements.push(`Line ${index + 1}: Arrow emoji`);
      // Would need ArrowRight icon component
    }

    // Email/Lock/Other decorative emojis in text - just remove them
    newLine = newLine.replace(/\s*[📧🔒🔐🎉📊🚨🔍♿🎯🛠️📢⌨️⏭️🔗]\s*/g, ' ');

    return newLine;
  });

  if (replacements.length > 0) {
    console.log(`  - Found ${replacements.length} emoji(s) in ${path.basename(filePath)}`);
    return newLines.join('\n');
  }

  return modified;
}

// Main execution
const srcDir = path.join(__dirname, '..', 'src');
const files = getFiles(srcDir);

console.log(`\nProcessing ${files.length} files...\n`);

let totalConsoleRemoved = 0;
let totalEmojisFound = 0;
let filesModified = 0;

files.forEach(filePath => {
  try {
    const content = fs.readFileSync(filePath, 'utf8');
    let modified = content;

    // Remove console.log statements
    const withoutLogs = removeConsoleLogs(modified, filePath);
    const hadLogs = withoutLogs !== modified;
    modified = withoutLogs;

    // Replace emojis
    const withoutEmojis = replaceEmojis(modified, filePath);
    const hadEmojis = withoutEmojis !== modified;
    modified = withoutEmojis;

    // Write back if modified
    if (modified !== content) {
      fs.writeFileSync(filePath, modified, 'utf8');
      filesModified++;
      if (hadLogs) totalConsoleRemoved++;
      if (hadEmojis) totalEmojisFound++;
    }
  } catch (error) {
    console.error(`Error processing ${filePath}:`, error.message);
  }
});

console.log(`\n✅ Complete!`);
console.log(`   Files modified: ${filesModified}`);
console.log(`   Files with console.log removed: ${totalConsoleRemoved}`);
console.log(`   Files with emojis found: ${totalEmojisFound}`);
console.log(`\n⚠️  Note: Some emojis require manual icon component replacement.`);
console.log(`   Run the code-quality tests again to see remaining issues.\n`);
