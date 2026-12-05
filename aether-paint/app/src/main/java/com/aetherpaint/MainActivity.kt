package com.aetherpaint

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import okhttp3.Call
import okhttp3.Callback
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import okhttp3.Response
import org.json.JSONObject
import org.json.JSONArray
import java.io.IOException
import java.util.concurrent.TimeUnit
import kotlin.coroutines.resume
import kotlin.coroutines.resumeWithException
import kotlinx.coroutines.suspendCancellableCoroutine

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { AetherApp() }
    }
}

// Long generations must not be cut off by the old 60-second callTimeout.
// Connection setup remains bounded; response reading can take up to ten minutes.
private val client = OkHttpClient.Builder()
    .connectTimeout(30, TimeUnit.SECONDS)
    .writeTimeout(2, TimeUnit.MINUTES)
    .readTimeout(10, TimeUnit.MINUTES)
    .callTimeout(10, TimeUnit.MINUTES)
    .retryOnConnectionFailure(true)
    .build()

private val bg = Color(0xFF101114)
private val panel = Color(0xFF1B1D22)
private val accent = Color(0xFFB8D6C2)

@Composable
fun AetherApp() {
    var base by remember { mutableStateOf("https://api.openai.com/v1") }
    var key by remember { mutableStateOf("") }
    var model by remember { mutableStateOf("") }
    var models by remember { mutableStateOf(listOf<String>()) }
    var prompt by remember { mutableStateOf("") }
    var status by remember { mutableStateOf("Add an API endpoint and key, then load models.") }
    var busy by remember { mutableStateOf(false) }
    var messages by remember { mutableStateOf(listOf("Aether: Ready. Connect a compatible AI endpoint to begin.")) }
    var activeCall by remember { mutableStateOf<Call?>(null) }
    var activeJob by remember { mutableStateOf<Job?>(null) }
    val scope = rememberCoroutineScope()

    MaterialTheme(colorScheme = darkColorScheme(primary = accent, background = bg, surface = panel)) {
        Column(Modifier.fillMaxSize().background(bg).padding(16.dp)) {
            Text("AETHER PAINT", color = Color.White, fontSize = 24.sp)
            Text("AI-assisted drawing studio • Early build", color = accent, fontSize = 12.sp)
            Spacer(Modifier.height(16.dp))
            Text("API CONNECTION", color = accent, fontSize = 12.sp)
            Field(base, { base = it }, "Base URL")
            Spacer(Modifier.height(8.dp))
            Field(key, { key = it }, "API key")
            Spacer(Modifier.height(8.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(enabled = !busy, onClick = {
                    busy = true
                    status = "Loading model list…"
                    activeJob = scope.launch {
                        try {
                            val result = withContext(Dispatchers.IO) { loadModels(base, key) }
                            models = result.first
                            status = result.second
                            if (model.isBlank() && models.isNotEmpty()) model = models.first()
                        } catch (e: Exception) {
                            status = "Model discovery failed: ${e.message ?: "Unknown error"}"
                        } finally {
                            busy = false
                            activeJob = null
                        }
                    }
                }) { Text("Load models") }
                if (models.isNotEmpty()) {
                    var expanded by remember { mutableStateOf(false) }
                    Box {
                        OutlinedButton(onClick = { expanded = true }, enabled = !busy) {
                            Text(model.ifBlank { "Select model" })
                        }
                        DropdownMenu(expanded = expanded, onDismissRequest = { expanded = false }) {
                            models.forEach { m ->
                                DropdownMenuItem(text = { Text(m) }, onClick = { model = m; expanded = false })
                            }
                        }
                    }
                }
            }
            Text(status, color = Color.LightGray, fontSize = 12.sp, modifier = Modifier.padding(vertical = 8.dp))
            HorizontalDivider(color = Color.DarkGray)
            Text("CREATIVE CHAT", color = accent, fontSize = 12.sp, modifier = Modifier.padding(top = 12.dp))
            LazyColumn(Modifier.weight(1f).fillMaxWidth().padding(vertical = 8.dp)) {
                items(messages) { msg ->
                    Text(msg, color = Color.White, modifier = Modifier.fillMaxWidth()
                        .padding(vertical = 6.dp).background(panel, RoundedCornerShape(10.dp)).padding(12.dp))
                }
            }
            Field(prompt, { prompt = it }, "Describe what you want to draw…")
            Spacer(Modifier.height(8.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
                Button(
                    enabled = !busy && prompt.isNotBlank() && model.isNotBlank() && key.isNotBlank(),
                    modifier = Modifier.weight(1f),
                    onClick = {
                        val ask = prompt.trim()
                        prompt = ""
                        messages = messages + "You: $ask"
                        busy = true
                        status = "Waiting for model response… (up to 10 minutes)"
                        activeJob = scope.launch {
                            try {
                                val answer = chat(base, key, model, ask) { activeCall = it }
                                messages = messages + "Aether: $answer"
                                status = "Response complete • $model"
                            } catch (e: CancellationException) {
                                status = "Request cancelled."
                                throw e
                            } catch (e: Exception) {
                                status = "Request failed: ${e.message ?: "Unknown error"}"
                                messages = messages + "Aether: Request failed. Check the endpoint, key, network, and provider limits."
                            } finally {
                                activeCall = null
                                activeJob = null
                                busy = false
                            }
                        }
                    }
                ) { Text(if (busy) "Working…" else "Send instruction") }

                if (busy) {
                    OutlinedButton(onClick = {
                        activeCall?.cancel()
                        activeJob?.cancel()
                        activeCall = null
                        busy = false
                        status = "Cancelling request…"
                    }) { Text("Cancel") }
                }
            }
            Text(
                "Long requests are allowed up to 10 minutes. This build is still chat-only: autonomous tool execution and drawing actions are not implemented yet.",
                color = Color.Gray, fontSize = 10.sp, modifier = Modifier.padding(top = 8.dp)
            )
            Text("API keys stay in memory for this session. Use trusted providers only.", color = Color.Gray, fontSize = 10.sp)
        }
    }
}

@Composable
private fun Field(value: String, onValue: (String) -> Unit, hint: String) {
    BasicTextField(value = value, onValueChange = onValue, singleLine = true,
        modifier = Modifier.fillMaxWidth().background(panel, RoundedCornerShape(10.dp)).padding(14.dp),
        textStyle = androidx.compose.ui.text.TextStyle(color = Color.White, fontSize = 14.sp),
        decorationBox = { inner ->
            if (value.isEmpty()) Text(hint, color = Color.Gray, fontSize = 14.sp)
            inner()
        })
}

private fun loadModels(base: String, key: String): Pair<List<String>, String> = try {
    val req = Request.Builder().url(base.trimEnd('/') + "/models")
        .header("Authorization", "Bearer $key").get().build()
    client.newCall(req).execute().use { res ->
        val body = res.body?.string().orEmpty()
        if (!res.isSuccessful) return Pair(emptyList(), "Model discovery failed (HTTP ${res.code}): ${body.take(180)}")
        val arr = JSONObject(body).optJSONArray("data") ?: JSONArray()
        val list = (0 until arr.length()).mapNotNull {
            arr.optJSONObject(it)?.optString("id")?.takeIf(String::isNotBlank)
        }
        Pair(list, if (list.isEmpty()) "No models returned. Check endpoint compatibility." else "${list.size} models found.")
    }
} catch (e: Exception) {
    Pair(emptyList(), "Connection error: ${e.message ?: "Unknown error"}")
}

private suspend fun chat(
    base: String,
    key: String,
    model: String,
    prompt: String,
    onCall: (Call) -> Unit
): String = suspendCancellableCoroutine { continuation ->
    val payload = JSONObject()
        .put("model", model)
        .put("messages", JSONArray().put(JSONObject().put("role", "user").put("content", prompt)))
        .put("temperature", 0.7)
    val request = Request.Builder()
        .url(base.trimEnd('/') + "/chat/completions")
        .header("Authorization", "Bearer $key")
        .post(payload.toString().toRequestBody("application/json".toMediaType()))
        .build()
    val call = client.newCall(request)
    onCall(call)
    continuation.invokeOnCancellation { call.cancel() }
    call.enqueue(object : Callback {
        override fun onFailure(call: Call, e: IOException) {
            if (continuation.isActive) continuation.resumeWithException(e)
        }

        override fun onResponse(call: Call, response: Response) {
            response.use {
                val body = it.body?.string().orEmpty()
                if (!continuation.isActive) return
                if (!it.isSuccessful) {
                    continuation.resume("Provider returned HTTP ${it.code}: ${body.take(500)}")
                    return
                }
                try {
                    val content = JSONObject(body).optJSONArray("choices")
                        ?.optJSONObject(0)?.optJSONObject("message")?.optString("content")
                        .orEmpty()
                    continuation.resume(content.ifBlank { "The provider returned an empty response." })
                } catch (e: Exception) {
                    continuation.resumeWithException(e)
                }
            }
        }
    })
}
