Param(
  [int]$Num = 500,
  [int]$Batch = 100
)

# Seed assets helper for Windows PowerShell
# Usage: .\scripts\seed_assets.ps1 -Num 500 -Batch 100

$venvActivate = ".\venv\Scripts\Activate.ps1"
if (Test-Path $venvActivate) {
    Write-Host "Activating venv..."
    & $venvActivate
} else {
    Write-Host "Virtual environment activation script not found at $venvActivate. Activate your venv manually." -ForegroundColor Yellow
}

# Initialize database (if SQL initializer exists)
if (Test-Path ".\sql\init_itim.sql") {
    Write-Host "Initializing database (you will be prompted for MySQL root password)..."
    mysql -u root -p < .\sql\init_itim.sql
} else {
    Write-Host "SQL init file not found at .\sql\init_itim.sql. Skipping DB init." -ForegroundColor Yellow
}

# Run the generator
Write-Host "Seeding $Num assets (batch size $Batch)..."
python .\generate_assets.py -n $Num -b $Batch

Write-Host "Seeding complete."
