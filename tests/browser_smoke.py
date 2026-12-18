"""Run with uvicorn on localhost and a Chromium executable (or Playwright installed browser)."""
import os,secrets
from pathlib import Path
from playwright.sync_api import sync_playwright
base=os.getenv('TEST_BASE_URL','http://localhost:8765')
out=Path('artifacts');out.mkdir(exist_ok=True)
with sync_playwright() as p:
    kwargs={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--no-zygote','--single-process']}
    if os.getenv('CHROMIUM_PATH'):kwargs['executable_path']=os.environ['CHROMIUM_PATH']
    b=p.chromium.launch(**kwargs)
    page=b.new_page(viewport={'width':1440,'height':900})
    errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(base);page.get_by_role('heading',name='Make data make sense.').wait_for()
    page.screenshot(path=str(out/'login.png'))
    page.get_by_label('Email').fill(secrets.token_hex(6)+'@test.local')
    page.get_by_label('Password').fill('browser-password-123')
    page.get_by_role('button',name='Create account',exact=True).click()
    page.get_by_role('button',name='Load retail demo').click()
    page.get_by_text('Total revenue').wait_for(timeout=30000)
    page.screenshot(path=str(out/'dashboard.png'),full_page=True)
    page.get_by_role('button',name='Ask a question').click()
    page.get_by_label('Business question').fill('Top 5 categories by revenue in West')
    page.get_by_role('button',name='Run analysis').click()
    page.get_by_text('Validation passed').wait_for(timeout=30000)
    page.screenshot(path=str(out/'agent.png'),full_page=True)
    assert not errors,errors
    page.set_viewport_size({'width':390,'height':844})
    page.screenshot(path=str(out/'mobile.png'),full_page=True)
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'Mobile overflow'
    page.get_by_role('button',name='Sign out').click()
    page.get_by_role('heading',name='Make data make sense.').wait_for()
    b.close()
print('Browser passed: auth, demo, dashboard, advanced query, mobile layout and sign-out.')
