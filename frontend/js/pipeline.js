document.addEventListener('DOMContentLoaded', () => {
    const questionInput = document.getElementById('question-input');

    function checkPrerequisites(requireQuestion = true) {
        if (!window.AppState.documentId) {
            Utils.showToast("Please upload a document first", "error");
            return false;
        }
        if (!window.AppState.filePath) {
            Utils.showToast("Document path missing. Please re-upload the PDF.", "error");
            return false;
        }
        if (requireQuestion) {
            const q = questionInput.value.trim();
            if (!q) {
                Utils.showToast("Please enter a question", "error");
                return false;
            }
            return q;
        }
        return true;
    }

    /**
     * Ensure the current document is embedded before retrieve/rerank/AI.
     * Re-embeds when document changes or force=true.
     */
    async function ensureEmbeddings(force = false) {
        const docId = window.AppState.documentId;
        const filePath = window.AppState.filePath;

        if (!force && window.AppState.embeddedDocumentId === docId && window.AppState.chunkCount > 0) {
            return {
                message: "Embeddings already available",
                total_chunks: window.AppState.chunkCount,
                processing_time_seconds: 0,
                collection_name: "documents",
            };
        }

        Utils.updateLoadingStep("Creating embeddings...");
        const res = await API.request(`${API.EMBEDDING}/embed`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                document_id: docId,
                file_path: filePath,
            }),
        }, "Embedding Service");

        if (!res.total_chunks) {
            throw new Error(
                res.message ||
                "No extractable text found. This PDF may be scanned/image-only. Use a text-based PDF."
            );
        }

        window.AppState.embeddedDocumentId = docId;
        window.AppState.chunkCount = res.total_chunks;
        return res;
    }

    // 1. Embeddings Action
    document.getElementById('btn-embeddings').addEventListener('click', async () => {
        if (!checkPrerequisites(false)) return;

        Utils.setLoading(true, "Running Embeddings...");
        ChatUI.clearOutput();

        try {
            const res = await ensureEmbeddings(true);

            Utils.showToast("Embeddings created successfully", "success");

            ChatUI.renderOutput(
                "N/A",
                "Embedding Service",
                `<strong>Embedding Status:</strong> ${res.message}<br><strong>Chunks Created:</strong> ${res.total_chunks}<br><strong>Collection Name:</strong> ${res.collection_name || "documents"}`,
                res.processing_time_seconds,
                res.total_chunks,
                0,
                res
            );
        } catch (error) {
            Utils.showToast(`Embeddings failed: ${error.message}`, "error");
        } finally {
            Utils.setLoading(false);
        }
    });

    // 2. Re-rank Action
    document.getElementById('btn-rerank').addEventListener('click', async () => {
        const query = checkPrerequisites(true);
        if (!query) return;

        Utils.setLoading(true, "Preparing document...");
        ChatUI.clearOutput();

        try {
            await ensureEmbeddings();

            Utils.updateLoadingStep("Retrieving chunks...");
            const retRes = await API.request(`${API.RETRIEVAL}/retrieve`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ query, top_k: 10, document_id: window.AppState.documentId }),
            }, "Retrieval Service");

            if (!retRes.chunks || retRes.chunks.length === 0) {
                throw new Error("No chunks retrieved to rerank. Try a different question or PDF.");
            }

            Utils.updateLoadingStep("Re-ranking...");
            const rerankRes = await API.request(`${API.RERANK}`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ query, chunks: retRes.chunks, top_k: 5 }),
            }, "Rerank Service");

            Utils.showToast("Re-ranking complete", "success");

            let formattedAnswer = `<strong>Top Reranked Chunks:</strong><br><br>`;
            rerankRes.ranked_chunks.forEach((c, i) => {
                formattedAnswer += `<div class="mb-2 p-2 bg-light border rounded"><strong>#${i + 1}</strong> (Score: ${c.rerank_score.toFixed(4)})<br><small class="text-muted">Page: ${c.metadata.page_number} | Section: ${c.metadata.section}</small><br>${c.content.substring(0, 150)}...</div>`;
            });

            ChatUI.renderOutput(
                query,
                "Rerank Service",
                formattedAnswer,
                rerankRes.rerank_time_seconds + retRes.retrieval_time_seconds,
                retRes.total_retrieved,
                rerankRes.ranked_chunks.length,
                rerankRes
            );
        } catch (error) {
            Utils.showToast(`Re-rank failed: ${error.message}`, "error");
        } finally {
            Utils.setLoading(false);
        }
    });

    // 3. Relevant Answer (Embed → Retrieve → Rerank)
    document.getElementById('btn-relevant').addEventListener('click', async () => {
        const query = checkPrerequisites(true);
        if (!query) return;

        Utils.setLoading(true, "Preparing document...");
        ChatUI.clearOutput();

        try {
            await ensureEmbeddings();

            Utils.updateLoadingStep("Finding relevant context...");
            const retRes = await API.request(`${API.RETRIEVAL}/retrieve`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ query, top_k: 10, document_id: window.AppState.documentId }),
            }, "Retrieval Service");

            Utils.updateLoadingStep("Filtering relevance...");
            const rerankRes = await API.request(`${API.RERANK}`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ query, chunks: retRes.chunks || [], top_k: 5 }),
            }, "Rerank Service");

            Utils.showToast("Relevant context fetched", "success");

            let formattedAnswer = `<strong>Most Relevant Context Found:</strong><br><br>`;
            if (rerankRes.ranked_chunks && rerankRes.ranked_chunks.length > 0) {
                rerankRes.ranked_chunks.forEach((c, i) => {
                    formattedAnswer += `<div class="mb-3 p-3 bg-light border rounded shadow-sm"><strong class="text-primary">Source ${i + 1}</strong> (Score: ${c.rerank_score.toFixed(4)})<br>${c.content}</div>`;
                });
            } else {
                formattedAnswer = "No relevant context found in the document.";
            }

            ChatUI.renderOutput(
                query,
                "Embed + Retrieval + Rerank",
                formattedAnswer,
                rerankRes.rerank_time_seconds + retRes.retrieval_time_seconds,
                retRes.total_retrieved,
                (rerankRes.ranked_chunks || []).length,
                rerankRes
            );
        } catch (error) {
            Utils.showToast(`Relevant Answer failed: ${error.message}`, "error");
        } finally {
            Utils.setLoading(false);
        }
    });

    // 4. Run AI (Embed → Retrieve → Rerank → Generate via Graph)
    document.getElementById('btn-run-ai').addEventListener('click', async () => {
        const query = checkPrerequisites(true);
        if (!query) return;

        Utils.setLoading(true, "Running full AI pipeline (Embed → Retrieve → Rerank → Generate)...");
        ChatUI.clearOutput();

        try {
            const activeModel = document.getElementById('active-model-display').textContent;

            const res = await API.request(`${API.GRAPH}/chat`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    query: query,
                    document_id: window.AppState.documentId,
                    file_path: window.AppState.filePath,
                    top_k: 5,
                    model_name: activeModel,
                }),
            }, "Graph Service");

            // Keep local embed cache in sync with what graph just did
            if (res.total_chunks > 0) {
                window.AppState.embeddedDocumentId = window.AppState.documentId;
                window.AppState.chunkCount = res.total_chunks;
            }

            Utils.showToast("AI Response Generated", "success");

            ChatUI.renderOutput(
                query,
                activeModel,
                res.answer,
                res.total_time,
                res.total_chunks || "Auto",
                res.sources ? res.sources.length : 0,
                res
            );
        } catch (error) {
            Utils.showToast(`Run AI failed: ${error.message}`, "error");
        } finally {
            Utils.setLoading(false);
        }
    });
});
