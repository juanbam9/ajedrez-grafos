CXX      = g++
CXXFLAGS = -std=c++17 -O2 -Wall
SRC      = src/cpp/main.cpp src/cpp/grafo.cpp src/cpp/algoritmos.cpp
HDR      = src/cpp/grafo.h src/cpp/algoritmos.h

bin/grafo: $(SRC) $(HDR)
	mkdir -p bin
	$(CXX) $(CXXFLAGS) -o bin/grafo $(SRC)

clean:
	rm -rf bin
