// Centralized API configuration

const API = {
    // Service URLs
    DOCUMENTS: "http://localhost:8001/documents",
    EMBEDDING: "http://localhost:8002/embedding",
    RETRIEVAL: "http://localhost:8003/retrieval",
    RERANK: "http://localhost:8004/rerank",
    LLM: "http://localhost:8005/llm",
    GRAPH: "http://localhost:8006/graph",

    /**
     * Generic fetch wrapper with error handling and logging
     */
    async request(url, options = {}, serviceName = "API") {
        const startTime = performance.now();
        let status = "Pending";
        
        try {
            const response = await fetch(url, options);
            const endTime = performance.now();
            const duration = ((endTime - startTime) / 1000).toFixed(2);
            
            status = response.ok ? "Success" : `Error ${response.status}`;
            
            // Log the request
            if(window.Utils) {
                window.Utils.addLog(serviceName, url, status, duration);
            }

            if (!response.ok) {
                let errorMsg = "Request failed";
                try {
                    const errorData = await response.json();
                    errorMsg = errorData.detail || errorMsg;
                } catch (e) {}
                throw new Error(errorMsg);
            }
            
            return await response.json();
        } catch (error) {
            const endTime = performance.now();
            const duration = ((endTime - startTime) / 1000).toFixed(2);
            if(window.Utils && status === "Pending") {
                window.Utils.addLog(serviceName, url, "Failed", duration);
            }
            throw error;
        }
    }
};

window.API = API;
