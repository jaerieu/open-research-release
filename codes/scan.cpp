// Stdout: every binary weight-15 word with <=6 blockers including the original words.
// Input: size followed by one 8-digit hex word per line on stdin, after validation by full.py.
#include <algorithm>
#include <array>
#include <bit>
#include <cstdint>
#include <iostream>
#include <vector>
using U = std::uint32_t;
int main(){
    int size;
    if(!(std::cin >> size) || (size!=527 && size!=646)) return 1;
    std::vector<U> code(size);
    for(U &x:code) if(!(std::cin >> std::hex >> x) || std::popcount(x)!=15) return 2;
    U extra;
    if(std::cin >> extra) return 3;
    std::array<std::vector<U>,16> lo;
    for(U x=0; x<65536; ++x)
        if(std::popcount(x)<=15) lo[std::popcount(x)].push_back(x);
    std::vector<std::vector<U>> low(65536);
    std::vector<std::array<U,7>> hist(65536, std::array<U,7>{});
    unsigned long long total=0;
    #pragma omp parallel for schedule(dynamic,16) reduction(+:total)
    for(int hi=0; hi<65535; ++hi){
        const auto& suffix=lo[15-std::popcount(U(hi))];
        total+=suffix.size();
        for(U x:suffix){
            U w=(U(hi)<<16)|x;
            int n=0, j=0;
            for(; j+16<=size && n<7; j+=16){
                int block=0;
                for(int k=0; k<16; ++k) block+=(std::popcount(w & code[j+k])>=10);
                n+=block;
            }
            if(n>=7) continue;
            for(; j<size; ++j) n+=(std::popcount(w & code[j])>=10);
            if(n<=6){
                ++hist[hi][n];
                if(size==646) low[hi].push_back(w);
            }
        }
    }
    if(total!=565722720ULL) return 4;
    std::cout<<total<<'\n';
    for(int n=0; n<=6; ++n){
        unsigned long long count=0;
        for(const auto &v:hist) count+=v[n];
        std::cout<<count<<'\n';
    }
    for(auto &v:low) for(U x:v) std::cout<<x<<'\n';
}
