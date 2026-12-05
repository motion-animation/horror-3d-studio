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
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONObject
import org.json.JSONArray
import java.util.concurrent.TimeUnit

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { AetherApp() }
    }
}

private val client = OkHttpClient.Builder().callTimeout(60, TimeUnit.SECONDS).build()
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
                }) { Text("Load models") }
                if (models.isNotEmpty()) {
                    var expanded by remember { mutableStateOf(false) }
                    Box {
                        OutlinedButton(onClick = { expanded = true }) { Text(model.ifBlank { "Select model" }) }
                        DropdownMenu(expanded = expanded, onDismissRequest = { expanded = false }) {
                            models.forEach { m -> DropdownMenuItem(text = { Text(m) }, onClick = { model = m; expanded = false }) }
                        }
                    }
                }
            }
            LaunchedEffect(busy, status) {
                if (busy && status == "Loading model list…") {
                    val result = withContext(Dispatchers.IO) { loadModels(base, key) }
                    models = result.first
                    status = result.second
                    if (model.isBlank() && models.isNotEmpty()) model = models.first()
                    busy = false
                }
            }
            Text(status, color = Color.LightGray, fontSize = 12.sp, modifier = Modifier.padding(vertical = 8.dp))
            HorizontalDivider(color = Color.DarkGray)
            Text("CREATIVE CHAT", color = accent, fontSize = 12.sp, modifier = Modifier.padding(top = 12.dp))
            LazyColumn(Modifier.weight(1f).fillMaxWidth().padding(vertical = 8.dp)) {
                items(messages) { msg -> Text(msg, color = Color.White, modifier = Modifier.fillMaxWidth().padding(vertical = 6.dp).background(panel, RoundedCornerShape(10.dp)).padding(12.dp)) }
            }
            Field(prompt, { prompt = it }, "Describe what you want to draw…")
            Spacer(Modifier.height(8.dp))
            Button(enabled = !busy && prompt.isNotBlank() && model.isNotBlank(), modifier = Modifier.fillMaxWidth(), onClick = {
                val ask = prompt
                prompt = ""
                messages = messages + "You: $ask"
                busy = true
                status = "Thinking…"
            }) { Text(if (busy) "Working…" else "Send instruction") }
            LaunchedEffect(busy, messages.size) {
                if (busy && status == "Thinking…") {
                    val ask = messages.lastOrNull()?.removePrefix("You: ") ?: ""
                    val reply = withContext(Dispatchers.IO) { chat(base, key, model, ask) }
                    messages = messages + "Aether: $reply"
                    status = "Connected model: $model"
                    busy = false
                }
            }
            Text("API keys stay in memory for this session. Use trusted providers only.", color = Color.Gray, fontSize = 10.sp, modifier = Modifier.padding(top = 8.dp))
        }
    }
}

@Composable
private fun Field(value: String, onValue: (String) -> Unit, hint: String) {
    BasicTextField(value = value, onValueChange = onValue, singleLine = true,
        modifier = Modifier.fillMaxWidth().background(panel, RoundedCornerShape(10.dp)).padding(14.dp),
        textStyle = androidx.compose.ui.text.TextStyle(color = Color.White, fontSize = 14.sp),
        decorationBox = { inner -> if (value.isEmpty()) Text(hint, color = Color.Gray, fontSize = 14.sp); inner() })
}

private fun loadModels(base: String, key: String): Pair<List<String>, String> = try {
    val url = base.trimEnd('/') + "/models"
    val req = Request.Builder().url(url).header("Authorization", "Bearer $key").get().build()
    client.newCall(req).execute().use { res ->
        val body = res.body?.string().orEmpty()
        if (!res.isSuccessful) return Pair(emptyList(), "Model discovery failed (HTTP ${res.code}): ${body.take(180)}")
        val arr = JSONObject(body).optJSONArray("data") ?: JSONArray()
        val list = (0 until arr.length()).mapNotNull { arr.optJSONObject(it)?.optString("id")?.takeIf(String::isNotBlank) }
        Pair(list, if (list.isEmpty()) "No models returned. Check endpoint compatibility." else "${list.size} models found.")
    }
} catch (e: Exception) { Pair(emptyList(), "Connection error: ${e.message}") }

private fun chat(base: String, key: String, model: String, prompt: String): String = try {
    val payload = JSONObject().put("model", model).put("messages", JSONArray().put(JSONObject().put("role", "user").put("content", prompt))).put("temperature", 0.7)
    val req = Request.Builder().url(base.trimEnd('/') + "/chat/completions")
        .header("Authorization", "Bearer $key").post(payload.toString().toRequestBody("application/json".toMediaType())).build()
    client.newCall(req).execute().use { res ->
        val body = res.body?.string().orEmpty()
        if (!res.isSuccessful) "Request failed (HTTP ${res.code}): ${body.take(250)}"
        else JSONObject(body).optJSONArray("choices")?.optJSONObject(0)?.optJSONObject("message")?.optString("content") ?: "Empty response"
    }
} catch (e: Exception) { "Connection error: ${e.message}" }
