# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""HTML templates for post export."""


def get_html_template() -> str:
    """
    Get default HTML template for post export.

    Returns clean, semantic HTML with:
    - SEO meta tags
    - Open Graph tags for social sharing
    - Twitter Card tags
    - Responsive design
    - Print-friendly styles
    """
    return """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">

    <!-- SEO Meta Tags -->
    <title>{{meta_title}}</title>
    <meta name="description" content="{{meta_description}}">
    <meta name="keywords" content="{{keywords}}">

    <!-- Open Graph / Facebook -->
    <meta property="og:type" content="article">
    <meta property="og:title" content="{{meta_title}}">
    <meta property="og:description" content="{{meta_description}}">

    <!-- Twitter Card -->
    <meta name="twitter:card" content="summary_large_image">
    <meta name="twitter:title" content="{{meta_title}}">
    <meta name="twitter:description" content="{{meta_description}}">

    <style>
        :root {
            --text-primary: #1a1a1a;
            --text-secondary: #666;
            --bg-primary: #ffffff;
            --bg-secondary: #f5f5f5;
            --border-color: #e0e0e0;
            --link-color: #0066cc;
            --code-bg: #f4f4f4;
        }

        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
            line-height: 1.6;
            color: var(--text-primary);
            background: var(--bg-primary);
            padding: 2rem 1rem;
            max-width: 800px;
            margin: 0 auto;
        }

        article {
            background: var(--bg-primary);
        }

        header {
            margin-bottom: 2rem;
            padding-bottom: 1.5rem;
            border-bottom: 2px solid var(--border-color);
        }

        h1 {
            font-size: 2.5rem;
            font-weight: 700;
            line-height: 1.2;
            margin-bottom: 1rem;
            color: var(--text-primary);
        }

        .meta {
            display: flex;
            gap: 1.5rem;
            font-size: 0.9rem;
            color: var(--text-secondary);
            flex-wrap: wrap;
        }

        .meta-item {
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }

        .content {
            font-size: 1.125rem;
            line-height: 1.8;
        }

        .content h2 {
            font-size: 2rem;
            font-weight: 600;
            margin-top: 2.5rem;
            margin-bottom: 1rem;
            color: var(--text-primary);
        }

        .content h3 {
            font-size: 1.5rem;
            font-weight: 600;
            margin-top: 2rem;
            margin-bottom: 0.75rem;
            color: var(--text-primary);
        }

        .content h4 {
            font-size: 1.25rem;
            font-weight: 600;
            margin-top: 1.5rem;
            margin-bottom: 0.5rem;
            color: var(--text-primary);
        }

        .content p {
            margin-bottom: 1.25rem;
        }

        .content ul, .content ol {
            margin-bottom: 1.25rem;
            padding-left: 2rem;
        }

        .content li {
            margin-bottom: 0.5rem;
        }

        .content a {
            color: var(--link-color);
            text-decoration: none;
            border-bottom: 1px solid transparent;
            transition: border-color 0.2s;
        }

        .content a:hover {
            border-bottom-color: var(--link-color);
        }

        .content code {
            background: var(--code-bg);
            padding: 0.2rem 0.4rem;
            border-radius: 3px;
            font-family: 'Courier New', Courier, monospace;
            font-size: 0.9em;
        }

        .content pre {
            background: var(--code-bg);
            padding: 1rem;
            border-radius: 5px;
            overflow-x: auto;
            margin-bottom: 1.25rem;
        }

        .content pre code {
            background: none;
            padding: 0;
        }

        .content blockquote {
            border-left: 4px solid var(--border-color);
            padding-left: 1rem;
            margin: 1.5rem 0;
            font-style: italic;
            color: var(--text-secondary);
        }

        .content table {
            width: 100%;
            border-collapse: collapse;
            margin: 1.5rem 0;
        }

        .content th, .content td {
            border: 1px solid var(--border-color);
            padding: 0.75rem;
            text-align: left;
        }

        .content th {
            background: var(--bg-secondary);
            font-weight: 600;
        }

        .content img {
            max-width: 100%;
            height: auto;
            border-radius: 5px;
            margin: 1.5rem 0;
        }

        footer {
            margin-top: 3rem;
            padding-top: 2rem;
            border-top: 1px solid var(--border-color);
            text-align: center;
            color: var(--text-secondary);
            font-size: 0.9rem;
        }

        /* Print Styles */
        @media print {
            body {
                padding: 0;
                max-width: 100%;
            }

            a {
                color: var(--text-primary);
                text-decoration: underline;
            }

            header {
                page-break-after: avoid;
            }

            h2, h3, h4 {
                page-break-after: avoid;
            }
        }

        /* Mobile Responsive */
        @media (max-width: 640px) {
            body {
                padding: 1rem 0.75rem;
            }

            h1 {
                font-size: 2rem;
            }

            .content {
                font-size: 1rem;
            }

            .content h2 {
                font-size: 1.75rem;
            }

            .content h3 {
                font-size: 1.35rem;
            }
        }
    </style>
</head>
<body>
    <article>
        <header>
            <h1>{{title}}</h1>
            <div class="meta">
                <span class="meta-item">
                    <span>📅</span>
                    <span>{{created_at}}</span>
                </span>
                <span class="meta-item">
                    <span>📝</span>
                    <span>{{word_count}} words</span>
                </span>
                <span class="meta-item">
                    <span>📊</span>
                    <span>Status: {{status}}</span>
                </span>
            </div>
        </header>

        <div class="content">
            {{content}}
        </div>

        <footer>
            {{branding_footer}}
        </footer>
    </article>
</body>
</html>
"""
