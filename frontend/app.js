// --- Navigation Logic ---
document.querySelectorAll('.nav-item').forEach(item => {
    item.addEventListener('click', function() {
        document.querySelectorAll('.nav-item').forEach(nav => nav.classList.remove('active'));
        this.classList.add('active');
        document.querySelectorAll('.section').forEach(sec => sec.classList.remove('active'));
        const targetId = this.getAttribute('data-target');
        document.getElementById(targetId).classList.add('active');
    });
});

document.getElementById('logoutBtn').addEventListener('click', () => {
    window.location.href = '/';
});

// --- Helper Functions ---
function showLoader(id) {
    document.getElementById(id).style.display = 'inline-block';
}
function hideLoader(id) {
    document.getElementById(id).style.display = 'none';
}
function showResult(boxId, content, isMarkdown = false) {
    const box = document.getElementById(boxId);
    box.style.display = 'block';
    if (isMarkdown && typeof marked !== 'undefined') {
        box.innerHTML = marked.parse(content);
    } else {
        // Fallback or plain text
        if(typeof content === 'object') {
            box.innerText = JSON.stringify(content, null, 2);
        } else {
            box.innerText = content;
        }
    }
}

// --- Chat Section ---
const chatForm = document.getElementById('chatForm');
const chatBox = document.getElementById('chatBox');
const chatInput = document.getElementById('chatInput');
const chatBtn = document.getElementById('chatBtn');

chatForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const text = chatInput.value.trim();
    if (!text) return;

    const userMsg = document.createElement('div');
    userMsg.className = 'msg user';
    userMsg.innerText = text;
    chatBox.appendChild(userMsg);
    
    chatInput.value = '';
    chatBtn.disabled = true;
    chatBtn.innerText = '...';
    chatBox.scrollTop = chatBox.scrollHeight;

    try {
        const res = await fetch('/api/chat', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ question: text })
        });
        const data = await res.json();
        
        const aiMsg = document.createElement('div');
        aiMsg.className = 'msg ai';
        if (typeof marked !== 'undefined') {
            aiMsg.innerHTML = marked.parse(data.answer || "Error");
        } else {
            aiMsg.innerText = data.answer || "Error processing request.";
        }
        chatBox.appendChild(aiMsg);
    } catch (err) {
        console.error(err);
        const aiMsg = document.createElement('div');
        aiMsg.className = 'msg ai';
        aiMsg.innerText = "Network Error.";
        chatBox.appendChild(aiMsg);
    } finally {
        chatBtn.disabled = false;
        chatBtn.innerText = 'Send';
        chatBox.scrollTop = chatBox.scrollHeight;
    }
});

// --- PDF Section: Upload ---
const pdfFilesInput = document.getElementById('pdfFiles');
const fileStatus = document.getElementById('fileStatus');
pdfFilesInput.addEventListener('change', (e) => {
    if (e.target.files.length > 0) {
        fileStatus.innerText = `${e.target.files.length} file(s) selected`;
    } else {
        fileStatus.innerText = 'No files selected';
    }
});

document.getElementById('uploadForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const files = pdfFilesInput.files;
    if (files.length === 0) return alert('Please select a file first.');

    const formData = new FormData();
    for(let i=0; i<files.length; i++) {
        formData.append('files', files[i]);
    }

    const btn = document.getElementById('uploadBtn');
    btn.disabled = true;
    showLoader('uploadLoader');
    document.getElementById('uploadResult').style.display = 'none';

    try {
        const res = await fetch('/api/upload_pdfs', {
            method: 'POST',
            body: formData
        });
        const data = await res.json();
        showResult('uploadResult', data.message || "Uploaded successfully.");
        loadPdfList();
    } catch (err) {
        showResult('uploadResult', "Upload failed.");
    } finally {
        btn.disabled = false;
        hideLoader('uploadLoader');
        pdfFilesInput.value = "";
        fileStatus.innerText = 'No files selected';
    }
});

async function loadPdfList() {
    try {
        const res = await fetch('/api/list_pdfs');
        const data = await res.json();
        const select = document.getElementById('pdfSelect');
        const checkboxContainer = document.getElementById('indexedPapersContainer');
        const comparePdf1 = document.getElementById('comparePdf1');
        const comparePdf2 = document.getElementById('comparePdf2');
        const reportPdf = document.getElementById('reportPdfSelect');
        const citationPdf = document.getElementById('citationPdfSelect');
        
        if (select) select.innerHTML = '<option value="">Select a PDF...</option>';
        if (checkboxContainer) checkboxContainer.innerHTML = '';
        if (comparePdf1) comparePdf1.innerHTML = '<option value="">Select a PDF...</option>';
        if (comparePdf2) comparePdf2.innerHTML = '<option value="">Select a PDF...</option>';
        if (reportPdf) reportPdf.innerHTML = '<option value="">Select a PDF...</option>';
        if (citationPdf) citationPdf.innerHTML = '<option value="">Select a PDF...</option>';
        
        if (data.pdfs) {
            data.pdfs.forEach(pdf => {
                if (select) {
                    const opt = document.createElement('option');
                    opt.value = pdf;
                    opt.innerText = pdf;
                    select.appendChild(opt);
                }
                
                if (comparePdf1) {
                    const opt1 = document.createElement('option');
                    opt1.value = pdf;
                    opt1.innerText = pdf;
                    comparePdf1.appendChild(opt1);
                }
                
                if (comparePdf2) {
                    const opt2 = document.createElement('option');
                    opt2.value = pdf;
                    opt2.innerText = pdf;
                    comparePdf2.appendChild(opt2);
                }
                
                const reportPdf = document.getElementById('reportPdfSelect');
                if (reportPdf) {
                    const opt3 = document.createElement('option');
                    opt3.value = pdf;
                    opt3.innerText = pdf;
                    reportPdf.appendChild(opt3);
                }
                
                const citationPdf = document.getElementById('citationPdfSelect');
                if (citationPdf) {
                    const opt4 = document.createElement('option');
                    opt4.value = pdf;
                    opt4.innerText = pdf;
                    citationPdf.appendChild(opt4);
                }
                
                if (checkboxContainer) {
                    // Add to Multi-PDF QA checkbox list
                    const label = document.createElement('label');
                    label.className = 'adv-checkbox';
                    const checkbox = document.createElement('input');
                    checkbox.type = 'checkbox';
                    checkbox.value = pdf;
                    checkbox.className = 'pdf-checkbox';
                    checkbox.checked = true; // Default to checked
                    label.appendChild(checkbox);
                    label.appendChild(document.createTextNode(pdf));
                    checkboxContainer.appendChild(label);
                }
            });
        }
    } catch (err) { }
}

// Mini upload handlers for Compare section
async function handleMiniUpload(fileInputId, loaderId, selectId) {
    const fileInput = document.getElementById(fileInputId);
    if (!fileInput || !fileInput.files.length) return;
    
    const uploadedName = fileInput.files[0].name; // capture before async
    const formData = new FormData();
    formData.append('files', fileInput.files[0]);
    
    const loaderEl = document.getElementById(loaderId);
    if (loaderEl) loaderEl.style.display = 'inline-block';
    
    try {
        const res = await fetch('/api/upload_pdfs', { method: 'POST', body: formData });
        if (!res.ok) {
            const errData = await res.json();
            alert("Upload error: " + (errData.detail || res.statusText));
            return;
        }
        const data = await res.json();
        console.log("Upload success:", data);
        
        await loadPdfList(); // refresh global lists
        
        // Auto-select the newly uploaded file
        const select = document.getElementById(selectId);
        if (select) {
            for (let i = 0; i < select.options.length; i++) {
                if (select.options[i].value === uploadedName) {
                    select.selectedIndex = i;
                    break;
                }
            }
        }
    } catch (err) {
        console.error("Upload failed:", err);
        alert("Upload failed: " + err.message);
    } finally {
        if (loaderEl) loaderEl.style.display = 'none';
        fileInput.value = "";
    }
}

document.getElementById('uploadPdf1')?.addEventListener('change', () => handleMiniUpload('uploadPdf1', 'uploadLoader1', 'comparePdf1'));
document.getElementById('uploadPdf2')?.addEventListener('change', () => handleMiniUpload('uploadPdf2', 'uploadLoader2', 'comparePdf2'));
document.getElementById('reportUploadPdf')?.addEventListener('change', () => handleMiniUpload('reportUploadPdf', 'reportUploadLoader', 'reportPdfSelect'));
document.getElementById('citationUploadPdf')?.addEventListener('change', () => handleMiniUpload('citationUploadPdf', 'citationUploadLoader', 'citationPdfSelect'));
document.getElementById('refreshPdfBtn').addEventListener('click', loadPdfList);
loadPdfList();

async function processPdf(endpoint, loaderId) {
    const filename = document.getElementById('pdfSelect').value;
    if (!filename) return alert('Please select a PDF first.');
    showLoader(loaderId);
    document.getElementById('processResult').style.display = 'none';
    try {
        const res = await fetch(endpoint, {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ filename })
        });
        
        if (!res.ok) {
            const errData = await res.json().catch(() => ({}));
            throw new Error(errData.detail || `Server error: ${res.status}`);
        }
        
        const data = await res.json();
        const content = data.content || data.summary || "No data returned.";
        showResult('processResult', content, true);
    } catch (err) {
        console.error("PDF Process Error:", err);
        showResult('processResult', `<div style="color: #ff6b6b; padding: 1rem;">Failed to process PDF: ${err.message}</div>`);
    } finally {
        hideLoader(loaderId);
    }
}
document.getElementById('readBtn').addEventListener('click', () => processPdf('/api/read_pdf', 'processLoader'));
document.getElementById('summarizeBtn').addEventListener('click', () => processPdf('/api/summarize_pdf', 'processLoader'));


// --- Multi-PDF QA ---
document.getElementById('selectAllPapersBtn')?.addEventListener('click', () => {
    document.querySelectorAll('#indexedPapersContainer .pdf-checkbox').forEach(cb => cb.checked = true);
});
document.getElementById('clearAllPapersBtn')?.addEventListener('click', () => {
    document.querySelectorAll('#indexedPapersContainer .pdf-checkbox').forEach(cb => cb.checked = false);
});

document.getElementById('multiQaForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const question = document.getElementById('multiQaInput').value.trim();
    if (!question) return;
    
    const checkboxes = document.querySelectorAll('#indexedPapersContainer .pdf-checkbox');
    const selectedPdfs = Array.from(checkboxes).filter(cb => cb.checked).map(cb => cb.value);
    
    const btn = document.getElementById('multiQaBtn');
    btn.disabled = true;
    showLoader('multiQaLoader');
    
    const resultBox = document.getElementById('multiQaResult');
    resultBox.style.display = 'none';
    
    try {
        const res = await fetch('/api/multi_qa', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ question, selected_pdfs: selectedPdfs })
        });
        
        if (!res.ok) {
            const errData = await res.json().catch(() => ({}));
            throw new Error(errData.detail || `Server error: ${res.status}`);
        }
        
        const data = await res.json();
        
        resultBox.style.display = 'flex';
        
        // 1. Synthesized Answer
        if (typeof marked !== 'undefined') {
            document.getElementById('qaAnswerContent').innerHTML = marked.parse(data.answer || "Error.");
        } else {
            document.getElementById('qaAnswerContent').innerText = data.answer || "Error.";
        }
        
        // 1.5 Cross-Paper Insights
        const insightsPanel = document.getElementById('qaInsightsPanel');
        const insightsContent = document.getElementById('qaInsightsContent');
        if (data.cross_paper_insights && data.cross_paper_insights.trim() !== "") {
            insightsPanel.style.display = 'block';
            insightsContent.innerHTML = typeof marked !== 'undefined' ? marked.parse(data.cross_paper_insights) : data.cross_paper_insights;
        } else {
            insightsPanel.style.display = 'none';
        }
        
        // 1.6 Evidence by Paper
        const evidencePanel = document.getElementById('qaEvidencePanel');
        const evidenceContent = document.getElementById('qaEvidenceContent');
        evidenceContent.innerHTML = '';
        if (data.evidence_by_paper && Array.isArray(data.evidence_by_paper) && data.evidence_by_paper.length > 0) {
            evidencePanel.style.display = 'block';
            data.evidence_by_paper.forEach(item => {
                const evidenceCard = document.createElement('div');
                evidenceCard.style.padding = '10px';
                evidenceCard.style.background = 'rgba(255,255,255,0.05)';
                evidenceCard.style.borderRadius = '5px';
                evidenceCard.style.borderLeft = '3px solid #4caf50';
                
                const title = document.createElement('h4');
                title.style.margin = '0 0 10px 0';
                title.style.color = 'var(--text-color)';
                title.innerText = `📄 ${item.paper}`;
                
                let evText = item.evidence;
                if (Array.isArray(evText)) {
                    evText = evText.map(e => '- ' + e).join('\n');
                }
                
                const evBody = document.createElement('div');
                evBody.innerHTML = typeof marked !== 'undefined' ? marked.parse(evText || '') : evText;
                
                evidenceCard.appendChild(title);
                evidenceCard.appendChild(evBody);
                evidenceContent.appendChild(evidenceCard);
            });
        } else {
            evidencePanel.style.display = 'none';
        }
        
        // 2. Sources Used
        const sourcesList = document.getElementById('qaSourcesList');
        sourcesList.innerHTML = '';
        if (data.sources && Array.isArray(data.sources) && data.sources.length > 0) {
            const grouped = {};
            data.sources.forEach(src => {
                if(!grouped[src.source]) grouped[src.source] = [];
                if(!grouped[src.source].includes(src.page)) grouped[src.source].push(src.page);
            });
            for(const [paper, pages] of Object.entries(grouped)) {
                const li = document.createElement('li');
                li.innerHTML = `✓ <strong>${paper}</strong> (Pages: ${pages.join(', ')})`;
                li.style.marginBottom = '5px';
                sourcesList.appendChild(li);
            }
        } else {
            sourcesList.innerHTML = '<li>No specific sources cited.</li>';
        }
        
        // 3. Evidence Strength
        const evidenceStr = data.evidence_strength || 'Insufficient';
        const evidenceBadge = document.getElementById('qaEvidenceStrength');
        evidenceBadge.innerText = evidenceStr;
        
        if (evidenceStr === 'Strong') evidenceBadge.style.color = '#4ade80';
        else if (evidenceStr === 'Moderate') evidenceBadge.style.color = '#facc15';
        else evidenceBadge.style.color = '#f87171';
        
        const searchWebBtn = document.getElementById('qaSearchWebBtn');
        if (searchWebBtn) {
            if (evidenceStr === 'Insufficient' || (data.answer && data.answer.includes('Insufficient evidence'))) {
                 searchWebBtn.style.display = 'inline-block';
                 searchWebBtn.onclick = (e) => {
                     e.preventDefault();
                     window.open(`https://www.google.com/search?q=${encodeURIComponent(question)}`, '_blank');
                 };
            } else {
                 searchWebBtn.style.display = 'none';
            }
        }
        
        // 4. Similar Questions
        const simList = document.getElementById('qaSimilarQuestions');
        simList.innerHTML = '';
        if (data.similar_questions && Array.isArray(data.similar_questions) && data.similar_questions.length > 0) {
            data.similar_questions.forEach(q => {
                const li = document.createElement('li');
                li.innerText = `• ${q}`;
                li.style.marginBottom = '5px';
                li.style.cursor = 'pointer';
                li.style.color = 'var(--text-secondary)';
                li.addEventListener('click', () => {
                    document.getElementById('multiQaInput').value = q;
                });
                li.addEventListener('mouseover', () => li.style.color = 'var(--accent)');
                li.addEventListener('mouseout', () => li.style.color = 'var(--text-secondary)');
                simList.appendChild(li);
            });
        } else {
            simList.innerHTML = '<li>None available.</li>';
        }
        
    } catch(err) {
        console.error("MultiQA Error:", err);
        resultBox.style.display = 'flex';
        document.getElementById('qaAnswerContent').innerText = "Request failed. Check console for details.";
        document.getElementById('qaInsightsPanel').style.display = 'none';
        document.getElementById('qaEvidencePanel').style.display = 'none';
        document.getElementById('qaSourcesList').innerHTML = '';
        document.getElementById('qaEvidenceStrength').innerText = 'Error';
        document.getElementById('qaSimilarQuestions').innerHTML = '';
    } finally {
        btn.disabled = false;
        hideLoader('multiQaLoader');
    }
});

// --- Literature Review ---
document.getElementById('reviewForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const topic = document.getElementById('reviewTopic').value.trim();
    if (!topic) return;

    // Collect all settings
    const reviewType = document.querySelector('input[name="reviewType"]:checked')?.value || 'Narrative Review';
    const publicationYears = document.getElementById('reviewYears').value;
    const peerReviewed = document.getElementById('reviewPeerReviewed').checked;
    const writingStyle = document.getElementById('reviewWritingStyle').value;
    const citationStyle = document.getElementById('reviewCitationStyle').value;
    const reviewLength = document.getElementById('reviewLength').value;
    const advancedOpts = Array.from(document.querySelectorAll('.review-adv-opt:checked')).map(cb => cb.value);

    const btn = document.getElementById('reviewBtn');
    btn.disabled = true;
    showLoader('reviewLoader');
    document.getElementById('reviewResult').style.display = 'none';
    try {
        const res = await fetch('/api/literature_review', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({
                topic,
                review_type: reviewType,
                publication_years: publicationYears,
                peer_reviewed: peerReviewed,
                writing_style: writingStyle,
                citation_style: citationStyle,
                review_length: reviewLength,
                advanced_options: advancedOpts
            })
        });
        const data = await res.json();
        showResult('reviewResult', data.review || "Error.", true);
    } catch(err) {
        showResult('reviewResult', "Request failed.");
    } finally {
        btn.disabled = false;
        hideLoader('reviewLoader');
    }
});

// --- Compare Papers ---
document.getElementById('compareForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const paper1 = document.getElementById('comparePdf1').value;
    const paper2 = document.getElementById('comparePdf2').value;
    
    if (!paper1 || !paper2) {
        return alert("Please select two papers to compare.");
    }
    
    const options = Array.from(document.querySelectorAll('.compare-opt:checked')).map(cb => cb.value);
    if (options.length === 0) {
        return alert("Please select at least one comparison option.");
    }

    console.log("Comparing:", paper1, "vs", paper2, "Options:", options);

    const btn = document.getElementById('compareBtn');
    btn.disabled = true;
    showLoader('compareLoader');
    document.getElementById('compareResult').style.display = 'none';
    try {
        const res = await fetch('/api/compare_papers', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ paper1, paper2, options })
        });
        if (!res.ok) {
            const errData = await res.json();
            console.error("Compare API Error:", errData);
            showResult('compareResult', "Error: " + (errData.detail || res.statusText));
            return;
        }
        const data = await res.json();
        console.log("Compare result:", data);
        showResult('compareResult', data.comparison || "Error.", true);
    } catch(err) {
        console.error("Compare failed:", err);
        showResult('compareResult', "Request failed: " + err.message);
    } finally {
        btn.disabled = false;
        hideLoader('compareLoader');
    }
});

// --- Report Generator ---
document.getElementById('reportForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    // Collect settings
    const reportType = document.querySelector('input[name="reportType"]:checked')?.value || 'Project Report';
    const selectedPdf = document.getElementById('reportPdfSelect').value;
    const maxPapers = parseInt(document.getElementById('reportMaxPapers').value) || 20;
    const citationStyle = document.getElementById('reportCitationStyle').value;
    const reportLength = document.querySelector('input[name="reportLength"]:checked')?.value || 'Detailed';
    const advancedOptions = Array.from(document.querySelectorAll('.report-adv-opt:checked')).map(cb => cb.value);

    if (!selectedPdf) return alert('Please select a PDF for the report.');

    const btn = document.getElementById('reportBtn');
    const loader = document.getElementById('reportLoader');
    btn.disabled = true;
    loader.style.display = 'inline-block';
    const resultBox = document.getElementById('reportResult');
    resultBox.style.display = 'none';
    
    try {
        const res = await fetch('/api/report', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({
                selected_pdf: selectedPdf,
                report_type: reportType,
                max_papers: maxPapers,
                citation_style: citationStyle,
                report_length: reportLength,
                advanced_options: advancedOptions
            })
        });
        
        if (!res.ok) throw new Error((await res.json()).detail || res.statusText);
        
        const data = await res.json();
        const reportMarkdown = data.report || "No report generated.";
        
        // Render Markdown
        let renderedHtml = "Error rendering markdown.";
        if (typeof marked !== 'undefined') {
            renderedHtml = marked.parse(reportMarkdown);
        } else {
            renderedHtml = `<pre style="white-space:pre-wrap; font-family:inherit;">${reportMarkdown}</pre>`;
        }
        
        // Append Download buttons as requested by the mockup
        renderedHtml += `
            <div style="margin-top: 2rem; padding-top: 1rem; border-top: 1px solid var(--border-color); display: flex; gap: 10px; flex-wrap: wrap;">
                <button class="btn-primary" style="padding: 10px 20px; font-size: 0.9rem;" onclick="alert('PDF generation not fully implemented yet.')">⬇ Download PDF</button>
                <button class="btn-primary" style="padding: 10px 20px; font-size: 0.9rem;" onclick="alert('DOCX generation not fully implemented yet.')">⬇ Download DOCX</button>
                <button class="btn-primary" style="padding: 10px 20px; font-size: 0.9rem;" onclick="navigator.clipboard.writeText(this.dataset.md); alert('Copied to clipboard!')" data-md="${encodeURIComponent(reportMarkdown).replace(/'/g, "%27")}">📋 Copy Markdown</button>
            </div>
        `;
        
        resultBox.innerHTML = renderedHtml;
        resultBox.style.display = 'block';
        
    } catch (err) {
        console.error("Report generation failed:", err);
        resultBox.innerHTML = `<div style="color: #ff6b6b; padding: 1rem;">Failed to generate report: ${err.message}</div>`;
        resultBox.style.display = 'block';
    } finally {
        btn.disabled = false;
        loader.style.display = 'none';
    }
});

// --- Citation Explorer ---
document.getElementById('citationForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const selectedPdf = document.getElementById('citationPdfSelect').value;
    if (!selectedPdf) return alert('Please select a PDF to extract citations from.');

    const options = Array.from(document.querySelectorAll('.citation-opt:checked')).map(cb => cb.value);
    if (options.length === 0) return alert('Please select at least one option.');

    const btn = document.getElementById('citationBtn');
    btn.disabled = true;
    showLoader('citationLoader');
    const resultBox = document.getElementById('citationResult');
    resultBox.style.display = 'none';

    try {
        const res = await fetch('/api/citations', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ 
                selected_pdf: selectedPdf,
                options: options
            })
        });
        
        if (!res.ok) throw new Error((await res.json()).detail || res.statusText);
        
        const data = await res.json();
        const content = data.citations || "No citations extracted.";
        
        // Render Markdown
        let renderedHtml = "Error rendering markdown.";
        if (typeof marked !== 'undefined') {
            renderedHtml = marked.parse(content);
        } else {
            renderedHtml = `<pre style="white-space:pre-wrap; font-family:inherit;">${content}</pre>`;
        }
        
        resultBox.innerHTML = renderedHtml;
        resultBox.style.display = 'block';
        
    } catch(err) {
        console.error("Citation extraction failed:", err);
        resultBox.innerHTML = `<div style="color: #ff6b6b; padding: 1rem;">Extraction failed: ${err.message}</div>`;
        resultBox.style.display = 'block';
    } finally {
        btn.disabled = false;
        hideLoader('citationLoader');
    }
});

// --- Paper Statistics ---
document.getElementById('statsBtn').addEventListener('click', async (e) => {
    const btn = e.target;
    btn.disabled = true;
    showLoader('statsLoader');
    document.getElementById('statsResult').style.display = 'none';
    try {
        const res = await fetch('/api/statistics');
        const data = await res.json();
        showResult('statsResult', data.stats || "Error.", false);
    } catch(err) {
        showResult('statsResult', "Request failed.");
    } finally {
        btn.disabled = false;
        hideLoader('statsLoader');
    }
});

// --- Paper Library ---
document.getElementById('libraryBtn').addEventListener('click', async (e) => {
    const btn = e.target;
    btn.disabled = true;
    showLoader('libraryLoader');
    document.getElementById('libraryResult').style.display = 'none';
    try {
        const res = await fetch('/api/list_pdfs');
        const data = await res.json();
        showResult('libraryResult', data.pdfs ? `Indexed Papers:\n\n${data.pdfs.join('\n')}` : "Error.", true);
    } catch(err) {
        showResult('libraryResult', "Request failed.");
    } finally {
        btn.disabled = false;
        hideLoader('libraryLoader');
    }
});
