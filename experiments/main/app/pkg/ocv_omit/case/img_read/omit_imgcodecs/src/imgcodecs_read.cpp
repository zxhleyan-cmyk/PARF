// Read a grayscale image from the given path and print its dimensions.
#include <opencv2/imgcodecs.hpp>
#include <iostream>

int main(int argc, char** argv) {
    if (argc < 2) {
        std::cerr << "usage: imgcodecs_read <image>\n";
        return 2;
    }
    cv::Mat image = cv::imread(argv[1], cv::IMREAD_GRAYSCALE);
    if (image.empty()) {
        std::cerr << "failed to read image\n";
        return 1;
    }
    std::cout << "OK rows=" << image.rows << " cols=" << image.cols << "\n";
    return 0;
}
