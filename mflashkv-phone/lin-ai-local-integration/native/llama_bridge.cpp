// 霖AI本地版 llama.cpp 桥。
// MFlashKV 手机版（基于 MiniMax 开源 MFlashKV 二改）集成：
// KV q8 量化减半 + 前缀 KV 复用（只解码新增后缀）+ 会话 KV 存 UFS 文件恢复。
// 模型文件由 App 下载到手机私有目录后传入路径；本文件不含任何模型权重。
#include "llama.h"
#include <cstring>
#include <mutex>
#include <string>
#include <vector>

static std::mutex g_mu;
static llama_model * g_model = nullptr;
static llama_context * g_ctx = nullptr;
static llama_sampler * g_sampler = nullptr;
static bool g_backend = false;
static std::vector<llama_token> g_kv_tokens; // 当前 KV 里已解码的 token 序列
static bool g_kv_valid = false;

static void set_out(char * out, int out_len, const std::string & s) {
    if (!out || out_len <= 0) return;
    size_t n = s.size();
    if (n >= (size_t)out_len) n = (size_t)out_len - 1;
    // 不要截断 UTF-8 多字节字符
    while (n > 0 && n < s.size() && ((unsigned char)s[n] & 0xC0) == 0x80) n--;
    memcpy(out, s.data(), n);
    out[n] = '\0';
}

extern "C" int lin_llama_load(const char * path, char * err, int err_len) {
    std::lock_guard<std::mutex> lock(g_mu);
    if (g_ctx) { llama_free(g_ctx); g_ctx = nullptr; }
    if (g_sampler) { llama_sampler_free(g_sampler); g_sampler = nullptr; }
    if (g_model) { llama_model_free(g_model); g_model = nullptr; }
    if (!g_backend) { llama_backend_init(); g_backend = true; }

    llama_model_params mp = llama_model_default_params();
    mp.n_gpu_layers = 0; // CPU 保底，后续再试 Vulkan/Hexagon
    g_model = llama_model_load_from_file(path, mp);
    if (!g_model) { set_out(err, err_len, "模型加载失败，文件可能没下完整"); return 1; }

    llama_context_params cp = llama_context_default_params();
    cp.n_ctx = 4096;
    cp.n_batch = 512;
    cp.n_ubatch = 512;
    cp.n_threads = 6;
    cp.n_threads_batch = 6;
    // MFlashKV 手机版: KV q8 量化, 体积约为 fp16 一半 (604MB->302MB @4096)
    cp.type_k = GGML_TYPE_Q8_0;
    cp.type_v = GGML_TYPE_Q8_0;
    cp.flash_attn_type = LLAMA_FLASH_ATTN_TYPE_AUTO; // V 量化需要 flash attn 时自动开
    g_kv_tokens.clear(); g_kv_valid = false;
    g_ctx = llama_init_from_model(g_model, cp);
    if (!g_ctx) { set_out(err, err_len, "上下文创建失败，内存可能不够"); return 2; }

    auto sp = llama_sampler_chain_default_params();
    g_sampler = llama_sampler_chain_init(sp);
    llama_sampler_chain_add(g_sampler, llama_sampler_init_top_k(40));
    llama_sampler_chain_add(g_sampler, llama_sampler_init_top_p(0.9f, 1));
    llama_sampler_chain_add(g_sampler, llama_sampler_init_temp(0.7f));
    llama_sampler_chain_add(g_sampler, llama_sampler_init_dist(42));
    set_out(err, err_len, "ok");
    return 0;
}

extern "C" int lin_llama_generate(const char * prompt, char * out, int out_len) {
    std::lock_guard<std::mutex> lock(g_mu);
    if (!g_model || !g_ctx || !g_sampler) { set_out(out, out_len, "模型还没加载"); return 1; }
    const llama_vocab * vocab = llama_model_get_vocab(g_model);
    std::string text(prompt ? prompt : "");

    int n = llama_tokenize(vocab, text.c_str(), (int32_t)text.size(), nullptr, 0, false, true);
    if (n == INT32_MIN) { set_out(out, out_len, "输入太长"); return 2; }
    int need = n < 0 ? -n : n;
    std::vector<llama_token> tokens(need);
    n = llama_tokenize(vocab, text.c_str(), (int32_t)text.size(), tokens.data(), need, false, true);
    if (n < 0) { set_out(out, out_len, "分词失败"); return 3; }
    tokens.resize(n);
    if ((int)tokens.size() > 3500) { set_out(out, out_len, "对话太长，先开新对话"); return 4; }

    llama_sampler_reset(g_sampler);
    // MFlashKV 手机版前缀复用: 与 KV 中已有 token 求公共前缀, 只解码新增后缀
    size_t prefix = 0;
    if (g_kv_valid) {
        size_t lim = tokens.size() < g_kv_tokens.size() ? tokens.size() : g_kv_tokens.size();
        while (prefix < lim && tokens[prefix] == g_kv_tokens[prefix]) prefix++;
        if (prefix == tokens.size() && prefix > 0) prefix--; // 留最后一个 token 重新解码拿 logits
        if (prefix < g_kv_tokens.size())
            llama_memory_seq_rm(llama_get_memory(g_ctx), 0, (llama_pos)prefix, -1);
    } else {
        llama_memory_clear(llama_get_memory(g_ctx), true);
    }
    g_kv_tokens.assign(tokens.begin(), tokens.begin() + prefix);
    g_kv_valid = true;

    // 分批喂入 prompt 新增后缀
    for (size_t i = prefix; i < tokens.size(); i += 512) {
        size_t chunk = tokens.size() - i;
        if (chunk > 512) chunk = 512;
        llama_batch batch = llama_batch_get_one(tokens.data() + i, (int32_t)chunk);
        if (llama_decode(g_ctx, batch) != 0) { set_out(out, out_len, "推理失败（喂入阶段）"); return 5; }
    }

    g_kv_tokens = tokens;
    std::string result;
    char piece[256];
    for (int step = 0; step < 512; step++) {
        llama_token id = llama_sampler_sample(g_sampler, g_ctx, -1);
        if (llama_vocab_is_eog(vocab, id)) break;
        int plen = llama_token_to_piece(vocab, id, piece, sizeof(piece), 0, false);
        if (plen > 0) result.append(piece, plen);
        if ((int)result.size() >= out_len - 64) break;
        llama_batch batch = llama_batch_get_one(&id, 1);
        if (llama_decode(g_ctx, batch) != 0) { g_kv_valid = false; break; }
        g_kv_tokens.push_back(id);
    }
    if (result.empty()) result = "（模型没有输出，再问一次）";
    set_out(out, out_len, result);
    return 0;
}

// MFlashKV 手机版: 会话 KV 存到 UFS 文件 (App 私有目录), 杀进程后恢复免重新 prefill
extern "C" int lin_llama_save_state(const char * path) {
    std::lock_guard<std::mutex> lock(g_mu);
    if (!g_ctx || !g_kv_valid || g_kv_tokens.empty()) return 1;
    return llama_state_save_file(g_ctx, path, g_kv_tokens.data(), g_kv_tokens.size()) ? 0 : 2;
}
extern "C" int lin_llama_load_state(const char * path, int * n_tokens_out) {
    std::lock_guard<std::mutex> lock(g_mu);
    if (!g_ctx) return 1;
    std::vector<llama_token> toks(4096);
    size_t n = 0;
    if (!llama_state_load_file(g_ctx, path, toks.data(), toks.size(), &n)) return 2;
    if (n > toks.size()) return 3;
    toks.resize(n);
    g_kv_tokens = toks; g_kv_valid = n > 0;
    if (n_tokens_out) *n_tokens_out = (int)n;
    return 0;
}
