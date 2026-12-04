// Create an identity matrix and check that its trace is four.
#include <opencv2/core.hpp>
#include <iostream>

int main() {
    cv::Mat m = cv::Mat::eye(4, 4, CV_32F);
    double trace = cv::trace(m)[0];
    std::cout << "OK trace=" << trace << "\n";
    return trace == 4.0 ? 0 : 1;
}
