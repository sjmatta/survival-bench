// Single-turn MiniCPM-o 5.5 audio inference. See run_minicpm_audio.py.
#include "audition.h"
#include "llama.h"
#include "nlohmann/json.hpp"
#include <cmath>
#include <fstream>
#include <iostream>
#include <stdexcept>

using json = nlohmann::json;

static void check(bool ok, const char *message) {
    if (!ok) throw std::runtime_error(message);
}

int main(int argc, char **argv) try {
    check(argc == 3, "expected model.gguf audio.gguf");
    llama_backend_init();
    auto *audio = audition_init(argv[2], {true, GGML_LOG_LEVEL_WARN});
    check(audio, "audio encoder load failed");
    llama_model *model = nullptr;
    llama_context *ctx = nullptr;
    std::string line;
    while (std::getline(std::cin, line)) {
        auto request = json::parse(line);
        std::ifstream file(request.at("pcm").get<std::string>(), std::ios::binary | std::ios::ate);
        std::streamoff bytes = file.tellg();
        check(bytes > 0 && bytes <= 30 * 16000 * 4 && bytes % 4 == 0, "invalid 16 kHz float PCM");
        // The offline encoder consumes complete one-second blocks only.
        std::vector<float> pcm(((bytes + 63999) / 64000) * 16000, 0);
        file.seekg(0);
        check(bool(file.read(reinterpret_cast<char *>(pcm.data()), bytes)), "short read");
        std::vector<float> embeddings;
        int n = audition_offline_encode_chunked(audio, 6, pcm.data(), pcm.size(), embeddings);
        check(n > 0 && !embeddings.empty(), "audio encoding failed");
        // Match the non-streaming processor's hop, stride-2 convolution
        // and five-frame pooling. Exclude tokens made solely from padding.
        int frames = (bytes / 4 + 159) / 160;
        int valid = ((frames + 1) / 2) / 5;
        check(valid > 0 && valid <= n && embeddings.size() % n == 0, "bad encoder length");
        embeddings.resize(embeddings.size() / n * valid);
        n = valid;
        double energy = 0;
        for (double v : embeddings) energy += v * v;
        check(energy > 0 && std::isfinite(energy), "invalid embeddings");
        json result = {{"audio_tokens", n}, {"embedding_rms", std::sqrt(energy / embeddings.size())}};
        if (request.value("encode_only", false)) {
            std::cout << result << std::endl;
            continue;
        }
        if (!model) {
            auto mp = llama_model_default_params();
            mp.n_gpu_layers = 99;
            model = llama_model_load_from_file(argv[1], mp);
            check(model, "model load failed");
            auto cp = llama_context_default_params();
            cp.n_ctx = 5120;
            cp.n_batch = cp.n_ubatch = 512;
            cp.flash_attn_type = LLAMA_FLASH_ATTN_TYPE_ENABLED;
            ctx = llama_init_from_model(model, cp);
            check(ctx, "context init failed");
        }
        check(embeddings.size() == size_t(n) * llama_model_n_embd(model), "audio dimension mismatch");
        llama_memory_clear(llama_get_memory(ctx), true);
        auto *vocab = llama_model_get_vocab(model);
        auto feed = [&](std::string text) {
            std::vector<llama_token> ids(text.size() + 8);
            int count = llama_tokenize(vocab, text.data(), text.size(), ids.data(), ids.size(), false, true);
            check(count > 0 && llama_decode(ctx, llama_batch_get_one(ids.data(), count)) == 0, "text prefill failed");
            return count;
        };
        int prefix = feed("<|im_start|>system\n" + request.at("system").get<std::string>() +
                          "<|im_end|>\n<|im_start|>user\n<|audio_start|>");
        llama_batch batch{};
        batch.n_tokens = n;
        batch.embd = embeddings.data();
        std::vector<llama_pos> positions(n * llama_n_pos_per_embd(model));
        for (size_t i = 0; i < positions.size(); ++i) positions[i] = prefix + i % n;
        batch.pos = positions.data();
        check(llama_decode(ctx, batch) == 0, "audio prefill failed");
        int suffix = feed("<|audio_end|>\n" + request.at("prompt").get<std::string>() +
                          "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n");
        result["prompt_tokens"] = prefix + n + suffix;
        auto *sampler = llama_sampler_chain_init(llama_sampler_chain_default_params());
        llama_sampler_chain_add(sampler, llama_sampler_init_temp(0.3f));
        llama_sampler_chain_add(sampler, llama_sampler_init_dist(42));
        std::string answer;
        result["finish_reason"] = "length";
        for (int i = 0; i < 4096; ++i) {
            auto token = llama_sampler_sample(sampler, ctx, -1);
            result["completion_tokens"] = i + 1;
            if (llama_vocab_is_eog(vocab, token)) {
                result["finish_reason"] = "stop";
                break;
            }
            char buf[1024];
            int len = llama_token_to_piece(vocab, token, buf, sizeof(buf), 0, true);
            check(len >= 0, "invalid token");
            answer.append(buf, len);
            check(llama_decode(ctx, llama_batch_get_one(&token, 1)) == 0, "decode failed");
        }
        llama_sampler_free(sampler);
        result["text"] = answer;
        std::cout << result << std::endl;
    }
    if (ctx) llama_free(ctx);
    if (model) llama_model_free(model);
    audition_free(audio);
    llama_backend_free();
} catch (const std::exception &e) {
    std::cerr << e.what() << std::endl;
    return 1;
}
