# The 55 checks

There are 55 checks in 6 areas. **20 are critical** (marked ★): these are the ones that stop pages from being crawled, indexed, read by AI or loaded fast. Results are pass / warn / fail, plus n/a (doesn't apply to this page) and info (optional, not scored). "Site" checks run once per domain, the rest run on every page.

The list deliberately leaves out checks most companies can't act on (Wikipedia entries, backlink counts, domain authority).

## 1. Crawl & Index (12 checks)
Can search engines and AI crawlers find and index every page?

| Check | Scope | Pass when |
|---|---|---|
| robots.txt in place ★ | site | /robots.txt returns 200 as plain text |
| XML sitemap found ★ | site | At least one valid XML sitemap |
| Sitemap listed in robots.txt | site | robots.txt has a Sitemap: line |
| Missing pages return 404 ★ | site | A made-up URL returns 404/410 |
| One preferred host (www/non-www) | site | The other www variant 301-redirects to the main host |
| Page returns 200 ★ | page | Final HTTP status 200 |
| No redirect hops | page | Listed URL loads without redirects (1 hop = warn) |
| Allowed by robots.txt ★ | page | Not disallowed for Googlebot or * |
| Indexable (no noindex) ★ | page | No noindex in meta robots or X-Robots-Tag |
| Canonical tag correct ★ | page | One absolute rel=canonical pointing to itself |
| Listed in sitemap | page | URL appears in an XML sitemap |
| hreflang valid | page | If used: absolute URLs incl. a self-reference |

## 2. AI & Answer Engines (10 checks)
Can ChatGPT, Claude, Perplexity and Gemini read and quote the site?

| Check | Scope | Pass when |
|---|---|---|
| llms.txt present | site | /llms.txt is markdown with a # title and links |
| llms-full.txt (optional) | site | /llms-full.txt exists (info only) |
| AGENTS.md (optional) | site | /AGENTS.md or /agents.md exists (info only) |
| AI crawlers allowed ★ | site | Answer-engine bots (OAI-SearchBot, ChatGPT-User, PerplexityBot, Claude-SearchBot, Googlebot, Bingbot) not blocked; training bots blocked = warn |
| Content visible without JavaScript ★ | page | 150+ words in raw HTML (80+ on homepage) |
| Snippets allowed | page | No nosnippet / max-snippet:0 |
| Question-style headings | page | Blog pages: 1+ H2/H3 phrased as a question |
| Lists or tables in content | page | Pages with 300+ words use lists or tables |
| Author and date shown | page | Blog posts show an author and a date |
| Content freshness | page | Blog posts updated within 12 months |

## 3. On-page SEO (12 checks)
Titles, descriptions, headings, language, images and social tags.

| Check | Scope | Pass when |
|---|---|---|
| Title tag present ★ | page | Non-empty <title> |
| Title length | page | 30-65 characters |
| Unique title | page | No other audited page shares the title |
| Meta description present | page | Non-empty meta description |
| Meta description length | page | 70-160 characters |
| Exactly one H1 ★ | page | One <h1> |
| Heading order | page | No skipped heading levels |
| Language declared | page | <html lang> set |
| Mobile viewport ★ | page | meta viewport width=device-width |
| Image alt text | page | All <img> have an alt attribute |
| Open Graph tags | page | og:title, og:description, og:image |
| X/Twitter card | page | twitter:card present |

## 4. Structured Data (6 checks)
schema.org JSON-LD that helps engines understand pages.

| Check | Scope | Pass when |
|---|---|---|
| Structured data present ★ | page | JSON-LD on the page |
| Structured data parses ★ | page | All JSON-LD blocks are valid JSON |
| Organization & WebSite schema | page | Homepage has Organization and WebSite |
| Article schema | page | Blog posts have Article/BlogPosting with headline, author, datePublished |
| Breadcrumb schema | page | Inner pages have BreadcrumbList |
| FAQ / HowTo schema | page | Q&A content is marked up (FAQPage/HowTo) |

## 5. Speed (Lighthouse lab) (8 checks)
Lighthouse lab tests on simulated mobile: score and Core Web Vitals.

| Check | Scope | Pass when |
|---|---|---|
| Performance score ★ | page | Lighthouse mobile >= 90 (50-89 warn) |
| Largest Contentful Paint ★ | page | <= 2.5 s (<= 4 s warn) |
| Layout shift (CLS) ★ | page | <= 0.1 (<= 0.25 warn) |
| Blocking time (TBT) | page | <= 200 ms (<= 600 ms warn) |
| Page weight | page | <= 3 MB (<= 5 MB warn) |
| Accessibility score | page | Lighthouse >= 90 (70-89 warn) |
| Best-practices score | page | Lighthouse >= 90 (70-89 warn) |
| Lighthouse SEO score | page | Lighthouse >= 90 (70-89 warn) |

## 6. Links & Security (7 checks)
HTTPS, security headers, compression and broken links.

| Check | Scope | Pass when |
|---|---|---|
| HTTP redirects to HTTPS ★ | site | http:// homepage ends on https:// |
| HSTS header | site | Strict-Transport-Security on homepage |
| Served over HTTPS ★ | page | Final URL is https:// |
| No mixed content | page | No http:// scripts, styles, frames or images on HTTPS page |
| Compression on | page | HTML sent with gzip/br/zstd |
| No broken internal links ★ | page | Internal links (up to 50) return < 400 |
| Internal links | page | 3+ internal links on the page |

Page types: home, product (product(s), platform, solutions, features, services, pricing, use-cases, integrations...), blog (blog(s), articles, news, insights, resources, guides...), other. Blog-only checks (author/date, freshness, Article schema) are n/a elsewhere, and so are homepage-only checks (Organization schema) on other pages.

Pages that robots.txt disallows are not opened. They fail "Allowed by robots.txt", and their other checks are n/a.

To explain a fix, use the "fix" text in `engine/checks.py`. It also appears in both report files.
