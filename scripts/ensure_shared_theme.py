#!/usr/bin/env python3
from pathlib import Path
import os, re, sys

root=Path(sys.argv[1] if len(sys.argv)>1 else "_site").resolve()
theme=root/"portfolio-theme.css"
if not theme.is_file():
 raise SystemExit("Shared stylesheet not found")

theme_link_pattern=re.compile(r'<link\b[^>]*href=["\'][^"\']*portfolio-theme\.css[^"\']*["\'][^>]*>',re.I)
stylesheet_pattern=re.compile(r'<link\b(?=[^>]*\brel=["\']stylesheet["\'])[^>]*>',re.I)
# This build step must never rewrite color values. It only attaches shared assets,
# privacy controls and the canonical stylesheet to generated HTML pages.

count=0
for page in root.rglob("*.html"):
 source=page.read_text(encoding="utf-8")
 if theme_meta.search(source):
  source=theme_meta.sub(normalize_theme_color,source,count=1)
 else:
  source=re.sub(r"</head>",'<meta name="theme-color" content="#0A0D12">\n</head>',source,count=1,flags=re.I)

 relative=os.path.relpath(theme,page.parent).replace(os.sep,"/")
 href=relative+"?v=20261117-css-layer-cleanup-v1"
 source=theme_link_pattern.sub("",source)

 styles=[]
 seen=set()
 def collect_stylesheet(match):
  tag=match.group(0)
  href_match=re.search(r'\bhref=["\']([^"\']+)["\']',tag,re.I)
  key=href_match.group(1) if href_match else tag
  if key not in seen:
   seen.add(key)
   styles.append(tag)
  return ""
 source=stylesheet_pattern.sub(collect_stylesheet,source)
 theme_link=f'<link rel="stylesheet" href="{href}">'
 style_block="\n".join(styles+[theme_link])
 if re.search(r"</head>",source,re.I):
  source=re.sub(r"</head>",style_block+"\n</head>",source,count=1,flags=re.I)
 else:
  source=style_block+"\n"+source

 if 'name="viewport"' not in source.lower():
  source=re.sub(r"<head([^>]*)>",r'<head\1>\n<meta name="viewport" content="width=device-width, initial-scale=1">',source,count=1,flags=re.I)

 # Add the policy link and consent controller to every published page.
 language_match=re.search(r"<html\b[^>]*\blang=['\"]([^'\"]+)",source,re.I)
 relative_page=page.relative_to(root).as_posix()
 english=relative_page.startswith("en/") or bool(language_match and language_match.group(1).lower().startswith("en"))
 policy_href=os.path.relpath(root/("en/privacy.html" if english else "privacidade.html"),page.parent).replace(os.sep,"/")
 policy_label="Privacy" if english else "Privacidade"
 preferences_label="Privacy preferences" if english else "Preferências de privacidade"
 if "privacy-footer-links" not in source:
  privacy_links=(f'<div class="privacy-footer-links">'
   f'<a href="{policy_href}">{policy_label}</a>'
   f'<a class="privacy-preferences-link" href="#privacy-preferences">{preferences_label}</a>'
   f'</div>')
  if re.search(r"</footer>",source,re.I):
   source=re.sub(r"</footer>",lambda match: privacy_links+"\n</footer>",source,count=1,flags=re.I)
  elif re.search(r"</body>",source,re.I):
   generated_footer=f'<footer class="site-footer privacy-generated-footer">{privacy_links}</footer>'
   source=re.sub(r"</body>",lambda match: generated_footer+"\n"+match.group(0),source,count=1,flags=re.I)
  else:
   source += f'<footer class="site-footer privacy-generated-footer">{privacy_links}</footer>'
 consent_src=os.path.relpath(root/"privacy-consent.js",page.parent).replace(os.sep,"/")
 consent_tag=f'<script src="{consent_src}" data-privacy-href="{policy_href}" defer></script>'
 consent_pattern=re.compile(r'<script\b[^>]*privacy-consent\.js[^>]*></script>',re.I)
 source=consent_pattern.sub('',source)
 if re.search(r"</body\s*>",source,re.I):
  source=re.sub(r"</body\s*>",lambda match: consent_tag+"\n"+match.group(0),source,count=1,flags=re.I)
 else:
  # Legacy pages may end after </footer> without closing body/html tags.
  source=source.rstrip()+"\n"+consent_tag
  if not re.search(r"</body\s*>",source,re.I):
   source += "\n</body>"
  if not re.search(r"</html\s*>",source,re.I):
   source += "\n</html>"
 page.write_text(source,encoding="utf-8")
 count+=1

print(f"Stylesheets deduplicated and canonical portfolio theme loaded last in the head of {count} HTML pages.")
