param(
  [string]$Message = "Update reading blog"
)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

python build.py --web
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

git add docs/
git status -s

$changes = git diff --cached --name-only
if (-not $changes) {
  Write-Host "No changes in docs/ to commit."
  exit 0
}

git commit -m $Message
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

$remote = git remote
if ($remote) {
  git push
} else {
  Write-Host "Committed locally. Add your GitHub remote first: git remote add origin https://github.com/EusdenLin/reading-blog.git; git push -u origin main"
}
